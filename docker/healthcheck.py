import http.client
import os
import socket

SOCKET_PATH = os.environ.get("HEALTHCHECK_UDS", "/run/udc-summary/api.sock")
HOST = os.environ.get("HEALTHCHECK_HOST")
PORT = int(os.environ.get("HEALTHCHECK_PORT", "8000"))


class UnixHTTPConnection(http.client.HTTPConnection):
    def __init__(self, socket_path: str, timeout: float = 3.0) -> None:
        super().__init__("localhost", timeout=timeout)
        self.socket_path = socket_path

    def connect(self) -> None:
        sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        sock.settimeout(self.timeout)
        sock.connect(self.socket_path)
        self.sock = sock


def main() -> int:
    connection: http.client.HTTPConnection
    if HOST:
        connection = http.client.HTTPConnection(HOST, PORT, timeout=3)
    else:
        connection = UnixHTTPConnection(SOCKET_PATH)
    try:
        connection.request("GET", "/healthz")
        response = connection.getresponse()
        response.read()
        return 0 if response.status == 200 else 1
    except (OSError, http.client.HTTPException):
        return 1
    finally:
        connection.close()


if __name__ == "__main__":
    raise SystemExit(main())
