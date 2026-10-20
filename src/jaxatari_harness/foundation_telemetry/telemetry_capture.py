"""Bounded native byte capture, never a claim about hidden provider traffic.

Failure is latched and re-raised by the coordinator before another broker poll.
A retained prefix is explicitly incomplete; it is never parsed as a full turn.
"""
import os
from pathlib import Path
import subprocess
import threading

from .telemetry_contract import TelemetryQuotaError


class NativeCapture:
    def __init__(self, private, selected):
        self.selected=selected;self.streams=[];self.paths=[];self.threads=[];self.error=None;self.lock=threading.Lock()
        try:
            for name,key in (("learner-events.jsonl","native_stdout_bytes"),("learner-stderr.log","native_stderr_bytes")):
                path=Path(private)/name
                descriptor=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
                self.streams.append((os.fdopen(descriptor,"wb"),selected[key]));self.paths.append(path)
        except BaseException as original:
            for stream,_ in self.streams:
                try:stream.close()
                except BaseException as error:original.add_note("Native capture initialization cleanup: "+type(error).__name__)
            raise

    def latch(self,error):
        with self.lock:
            if self.error is None:self.error=error

    def check(self):
        with self.lock:error=self.error
        if error is not None:raise error

    def attach(self,child):
        for pipe,(stream,ceiling) in zip((child.stdout,child.stderr),self.streams):
            thread=threading.Thread(target=self._drain,args=(pipe,stream,ceiling),daemon=True,name="bounded-native-capture")
            self.threads.append(thread);thread.start()

    def _drain(self,pipe,stream,ceiling):
        used=0
        try:
            while True:
                chunk=os.read(pipe.fileno(),65536)
                if not chunk:break
                prefix=chunk[:max(0,ceiling-used)]
                if prefix:stream.write(prefix);stream.flush();used+=len(prefix)
                if len(prefix)!=len(chunk):raise TelemetryQuotaError("Native output byte quota exhausted; retained prefix incomplete")
        except BaseException as error:self.latch(error)
        finally:
            try:stream.close()
            except BaseException as error:self.latch(error)
            try:pipe.close()
            except BaseException as error:self.latch(error)

    def close(self):
        for thread in self.threads:thread.join(timeout=2)
        if any(thread.is_alive() for thread in self.threads):
            self.latch(TimeoutError("Native output drain did not close; retained prefix incomplete"))
        if not self.threads:
            for stream,_ in self.streams:
                try:stream.close()
                except BaseException as error:self.latch(error)
        self.check()

    def snapshot(self):
        result = {"status":"failed_prefix_incomplete" if self.error is not None else "drained" if self.threads and all(not t.is_alive() for t in self.threads) else "open",
            "error_type":type(self.error).__name__ if self.error is not None else None,
            "stdout_bytes":None,"stderr_bytes":None,"complete_provider_transport":None,
            "drain_threads_stopped":all(not thread.is_alive() for thread in self.threads)}
        for key,path in zip(("stdout_bytes","stderr_bytes"),self.paths):
            try:result[key]=path.stat().st_size
            except OSError as error:result['metadata_error_type']=type(error).__name__
        return result

    @staticmethod
    def popen_options():
        return {"stdout":subprocess.PIPE,"stderr":subprocess.PIPE,"text":False}
