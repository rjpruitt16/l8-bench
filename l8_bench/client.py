"""Granville client for sending benchmark requests."""

import socket
import uuid
import tempfile
import os
import msgpack
from dataclasses import dataclass
from typing import Optional


@dataclass
class Response:
    """Response from Granville."""
    id: str
    text: str
    priority: str
    latency_ms: float


class GranvilleClient:
    """Client for communicating with Granville over Unix socket."""

    def __init__(self, socket_path: str = "/tmp/granville.sock"):
        self.socket_path = socket_path

    def send(
        self,
        text: str,
        max_tokens: int = 64,
        ranked: bool = False,
        priority: Optional[str] = None,
        timeout: float = 30.0,
    ) -> Response:
        """Send a prompt to Granville and wait for response."""
        import time

        request_id = str(uuid.uuid4())[:8]

        # Create callback socket for receiving response
        callback_path = os.path.join(tempfile.gettempdir(), f"l8bench-{request_id}.sock")

        try:
            # Set up callback listener
            callback_sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            callback_sock.bind(callback_path)
            callback_sock.listen(1)
            callback_sock.settimeout(timeout)

            # Build request
            request = {
                "id": request_id,
                "text": text,
                "callback": callback_path,
                "ranked": ranked,
                "max_tokens": max_tokens,
            }
            if priority:
                request["priority"] = priority

            # Send request to Granville
            start_time = time.perf_counter()

            client = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            client.connect(self.socket_path)
            client.sendall(msgpack.packb(request))

            # Read ACK
            ack_data = client.recv(4096)
            ack = msgpack.unpackb(ack_data)
            client.close()

            if ack.get("status") != "accepted":
                raise RuntimeError(f"Request rejected: {ack.get('error', 'unknown')}")

            # Wait for response on callback socket
            conn, _ = callback_sock.accept()
            response_data = b""
            while True:
                chunk = conn.recv(4096)
                if not chunk:
                    break
                response_data += chunk
            conn.close()

            end_time = time.perf_counter()
            latency_ms = (end_time - start_time) * 1000

            # Parse response
            response = msgpack.unpackb(response_data)

            # Extract text from tool_input_json (it's a JSON array)
            import json
            tool_input = response.get("tool_input_json", '[""]')
            text_response = json.loads(tool_input)[0] if tool_input else ""

            return Response(
                id=response.get("id", request_id),
                text=text_response,
                priority=response.get("priority", "NORMAL"),
                latency_ms=latency_ms,
            )

        finally:
            callback_sock.close()
            if os.path.exists(callback_path):
                os.unlink(callback_path)

    def ping(self) -> bool:
        """Check if Granville is reachable."""
        try:
            sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            sock.settimeout(2.0)
            sock.connect(self.socket_path)
            sock.close()
            return True
        except (socket.error, OSError):
            return False
