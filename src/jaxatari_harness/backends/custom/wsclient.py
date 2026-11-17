"""Minimal RFC 6455 client: one persistent connection and bounded messages.

Standard library only, so the pinned account interpreter needs no new package.
Every blocking call takes a monotonic deadline. Received message size is
checked from each frame header before its payload is read.
"""
import base64
import hashlib
import os
import select
import socket
import ssl
import struct
import time

GUID = '258EAFA5-E914-47DA-95CA-C5AB0DC85B11'
HEAD_BYTES = 16384


class Closed(OSError):
    """The peer sent a close frame or the stream ended."""


class ProtocolError(ValueError):
    pass


class MessageLimit(ValueError):
    pass


class Rejected(Exception):
    def __init__(self, status, body):
        super().__init__(status)
        self.status, self.body = status, body


def _mask(data, mask):
    n = len(data)
    return (int.from_bytes(data, 'big') ^ int.from_bytes((mask * (n // 4 + 1))[:n], 'big')).to_bytes(n, 'big')


class Connection:
    def __init__(self, host, port, tls, path, headers, deadline):
        self.buf = b''
        self.response_headers = {}  # lower-cased upgrade response headers
        raw = socket.create_connection((host, port), timeout=max(0.001, deadline - time.monotonic()))
        try:
            self.sock = ssl.create_default_context().wrap_socket(raw, server_hostname=host) if tls else raw
        except BaseException:
            raw.close()
            raise
        try:
            self._handshake(host, port, tls, path, headers, deadline)
        except BaseException:
            self.sock.close()
            raise

    def _timeout(self, deadline):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise socket.timeout('deadline')
        self.sock.settimeout(remaining)

    def _handshake(self, host, port, tls, path, headers, deadline):
        key = base64.b64encode(os.urandom(16)).decode()
        authority = host if port == (443 if tls else 80) else f'{host}:{port}'
        lines = [f'GET {path} HTTP/1.1', f'Host: {authority}', 'Upgrade: websocket', 'Connection: Upgrade',
                 f'Sec-WebSocket-Key: {key}', 'Sec-WebSocket-Version: 13',
                 *(f'{name}: {value}' for name, value in headers.items())]
        self._timeout(deadline)
        self.sock.sendall(('\r\n'.join(lines) + '\r\n\r\n').encode())
        head = b''
        while b'\r\n\r\n' not in head:
            if len(head) > HEAD_BYTES:
                raise ProtocolError('handshake response too large')
            self._timeout(deadline)
            chunk = self.sock.recv(4096)
            if not chunk:
                raise Closed('handshake closed')
            head += chunk
        head, self.buf = head.split(b'\r\n\r\n', 1)
        status_line, *fields = head.decode('latin-1').split('\r\n')
        try:
            status = int(status_line.split(' ', 2)[1])
        except (IndexError, ValueError):
            raise ProtocolError('invalid handshake status') from None
        values = {name.strip().lower(): value.strip() for name, _, value in (f.partition(':') for f in fields)}
        if status != 101:
            body = self.buf
            try:
                want = min(int(values.get('content-length', 0)), 16384)
            except ValueError:
                want = 0
            while len(body) < want:
                self._timeout(deadline)
                chunk = self.sock.recv(4096)
                if not chunk:
                    break
                body += chunk
            raise Rejected(status, body[:want])
        self.response_headers = values
        accept = base64.b64encode(hashlib.sha1((key + GUID).encode()).digest()).decode()
        if values.get('upgrade', '').lower() != 'websocket' or values.get('sec-websocket-accept') != accept:
            raise ProtocolError('invalid upgrade response')

    def _recv(self, count, deadline):
        while len(self.buf) < count:
            self._timeout(deadline)
            chunk = self.sock.recv(65536)
            if not chunk:
                raise Closed('stream ended')
            self.buf += chunk
        data, self.buf = self.buf[:count], self.buf[count:]
        return data

    def _send(self, opcode, data, deadline):
        size = len(data)
        head = bytes([0x80 | opcode])
        if size < 126:
            head += bytes([0x80 | size])
        elif size < 65536:
            head += bytes([0x80 | 126]) + struct.pack('!H', size)
        else:
            head += bytes([0x80 | 127]) + struct.pack('!Q', size)
        mask = os.urandom(4)
        self._timeout(deadline)
        self.sock.sendall(head + mask + _mask(data, mask))

    def send_text(self, data, deadline):
        self._send(1, data, deadline)

    def _frame(self, deadline, room):
        first, second = self._recv(2, deadline)
        opcode, size = first & 15, second & 127
        if first & 0x70 or second & 0x80:
            raise ProtocolError('reserved bit or masked server frame')
        if size == 126:
            size = struct.unpack('!H', self._recv(2, deadline))[0]
        elif size == 127:
            size = struct.unpack('!Q', self._recv(8, deadline))[0]
        if opcode >= 8:
            if not first & 0x80 or size > 125:
                raise ProtocolError('invalid control frame')
        elif size > room:
            raise MessageLimit('message exceeds limit')
        return bool(first & 0x80), opcode, self._recv(size, deadline)

    def message(self, limit, deadline):
        """The next text message of at most `limit` bytes (any size for None). Pings are answered."""
        parts, total, open_message = [], 0, False
        while True:
            fin, opcode, data = self._frame(deadline, float('inf') if limit is None else limit - total)
            if opcode == 9:
                self._send(10, data, deadline)
            elif opcode == 10:
                pass
            elif opcode == 8:
                raise Closed('close frame')
            elif opcode == (0 if open_message else 1):
                parts.append(data)
                total += len(data)
                open_message = not fin
                if fin:
                    return b''.join(parts)
            else:
                raise ProtocolError('unexpected frame')

    def alive(self):
        """False when the peer has closed or sent anything while idle."""
        deadline = time.monotonic() + 1
        try:
            while True:
                readable = bool(self.buf) or bool(select.select([self.sock], [], [], 0)[0]) or (
                    isinstance(self.sock, ssl.SSLSocket) and self.sock.pending() > 0)
                if not readable:
                    return True
                _, opcode, data = self._frame(deadline, 0)
                if opcode == 9:
                    self._send(10, data, deadline)
                elif opcode != 10:
                    return False
        except (OSError, ProtocolError, MessageLimit):
            return False

    def close(self):
        try:
            self._send(8, b'\x03\xe8', time.monotonic() + 1)
        except OSError:
            pass
        self.sock.close()
