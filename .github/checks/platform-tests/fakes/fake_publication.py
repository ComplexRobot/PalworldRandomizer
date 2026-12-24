import http.client
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

PAGE = b"<!DOCTYPE html>\n<html>\n<head>\n<title>App</title>\n</head>\n<body><script src=\"Host.js\"></script></body>\n"


# A small publication of a browser app and a folder with a report script, in a temporary folder until it is removed. A
# file that a thread of a server still holds open on Windows stays behind.
class FakePublication:
    # Writes the files.
    def __init__(self) -> None:
        self._folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.publication = Path(self._folder.name, "wwwroot")
        self.scripts = Path(self._folder.name, "scripts")
        self.publication.mkdir()
        (self.scripts / "PageReports").mkdir(parents=True)
        (self.publication / "index.html").write_bytes(PAGE)
        (self.publication / "Host.js").write_bytes(b"start();")
        (self.scripts / "PageReports" / "ReportPage.js").write_bytes(b"report();")

    # Deletes the files.
    def remove(self) -> None:
        self._folder.cleanup()


# Sends a request to the address, for its file or, when a message is given, with the method and the message of the
# report script, and returns the answer's status, type and content.
def request(address: str, message: str | None = None) -> tuple[int, str | None, bytes]:
    parts = urlsplit(address)
    connection = http.client.HTTPConnection(parts.netloc, timeout=10)

    try:
        connection.request("GET" if message is None else "report", parts.path, message)

        with connection.getresponse() as answer:
            return answer.status, answer.getheader("Content-Type"), answer.read()
    finally:
        connection.close()
