import http.client
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

PAGE = b"<!DOCTYPE html>\n<html>\n<head>\n<title>App</title>\n</head>\n<body><script src=\"Host.js\"></script></body>\n"


# A small publication of a browser app, in a temporary folder until it is removed. A file that a thread of a server
# still holds open on Windows stays behind.
class FakePublication:
    # Writes the files.
    def __init__(self) -> None:
        self._folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.publication = Path(self._folder.name, "wwwroot")
        self.publication.mkdir()
        (self.publication / "index.html").write_bytes(PAGE)
        (self.publication / "Host.js").write_bytes(b"start();")

    # Deletes the files.
    def remove(self) -> None:
        self._folder.cleanup()


# Asks for the file at the address, and returns the answer's status, type and content.
def request(address: str) -> tuple[int, str | None, bytes]:
    parts = urlsplit(address)
    connection = http.client.HTTPConnection(parts.netloc, timeout=10)

    try:
        connection.request("GET", parts.path)

        with connection.getresponse() as answer:
            return answer.status, answer.getheader("Content-Type"), answer.read()
    finally:
        connection.close()
