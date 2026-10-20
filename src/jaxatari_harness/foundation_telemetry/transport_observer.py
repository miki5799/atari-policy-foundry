"""Opt-in explicit send boundary. This is not a hidden native-CLI transport hook."""
import json
from .telemetry import digest, usage


class TransportObserver:
    def __init__(self, writer, *, synthetic=False):
        self.writer, self.synthetic = writer, synthetic

    def request(self, request_id, payload, send, *, max_attempts=2, compact=None):
        if type(max_attempts) is not int or not 1 <= max_attempts <= 10:
            raise ValueError("Bounded attempt count required")
        current = payload
        for attempt in range(1, max_attempts + 1):
            text = json.dumps(current, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
            correlation = {"request_id": request_id, "attempt": attempt}
            self.writer.emit("request_started", boundary="http_attempt", correlation=correlation,
                context_sha256=digest(text.encode()), input_characters=len(text), input_utf8_bytes=len(text.encode()), local_input_tokens=None)
            try:
                status, response = send(current)
            except Exception as error:
                self.writer.emit("request_failed", boundary="http_attempt", correlation=correlation, error_type=type(error).__name__)
                raise
            self.writer.emit("request_completed", boundary="http_attempt", correlation=correlation,
                http_status=status, succeeded=200 <= status < 300,
                reported_usage=usage(response.get("usage") if isinstance(response, dict) else None,
                    origin="transport_synthetic" if self.synthetic else "transport_reported"))
            if 200 <= status < 300:
                return response
            if status == 413 and compact is not None and attempt < max_attempts:
                self.writer.emit("compaction_started", boundary="explicit_projection", correlation=correlation)
                try:
                    replacement = compact(current)
                except Exception as error:
                    self.writer.emit("compaction_failed", boundary="explicit_projection", correlation=correlation, error_type=type(error).__name__)
                    raise
                after = json.dumps(replacement, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
                self.writer.emit("compaction", boundary="explicit_projection", correlation=correlation,
                    before_characters=len(text), after_characters=len(after), before_utf8_bytes=len(text.encode()), after_utf8_bytes=len(after.encode()))
                current, reason = replacement, "explicit_context_projection"
            elif (status == 429 or 500 <= status < 600) and attempt < max_attempts:
                reason = "http_retryable_status"
            else:
                raise RuntimeError("Transport request failed at bounded attempt")
            self.writer.emit("retry", boundary="http_attempt", correlation=correlation, reason=reason, next_attempt=attempt + 1)
        raise RuntimeError("Transport attempts exhausted")
