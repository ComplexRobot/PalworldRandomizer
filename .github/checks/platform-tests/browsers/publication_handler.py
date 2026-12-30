import http.server
import io
import os
from typing import BinaryIO

from browsers.planted_files import PLANT_PAGE, PLANT_PATH

# The path that the publication is served under.
SUBPATH = "/PalworldRandomizer/"

# The path in the publication of the script of the app's service worker, and the name of the script that starts .NET.
WORKER_PATH = "/IsolationWorker.js"
DOTNET_SCRIPT = "dotnet.js"


# Answers a request for a file of the publication or for PLANT_PATH under SUBPATH, and with 404 for every other path and
# for the file names it refuses. Keeps the path of every request in paths.
class PublicationHandler(http.server.SimpleHTTPRequestHandler):
    # The types that a browser requires of these files, which the registry of Windows can name otherwise.
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, ".css": "text/css",
        ".js": "text/javascript", ".wasm": "application/wasm"}

    # Answers the one request that the further arguments of the web server hold.
    def __init__(self, paths: list[str], refused: frozenset[str], *arguments: object, **options: object) -> None:
        self._paths = paths
        self._refused = refused
        super().__init__(*arguments, **options)

    # Keeps the request's path and maps it into the publication before the handler of GET and HEAD reads the file.
    # Answers 404 when the path lies outside the subpath or names a refused file.
    def send_head(self) -> BinaryIO | None:
        self._paths.append(self.path)
        path = self.path.split("?", 1)[0]

        if not path.startswith(SUBPATH) or os.path.basename(path) in self._refused:
            self.send_error(404)
            return None

        self.path = "/" + self.path[len(SUBPATH):]
        return self.send_file()

    # Sends the headers of the file that the path names in the publication or of PLANT_PAGE, and returns the file, None
    # after an error.
    def send_file(self) -> BinaryIO | None:
        if self.path == f"/{PLANT_PATH}":
            return self.send_content(PLANT_PAGE, "text/html")

        return super().send_head()

    # Sends the headers of a file with the content and the type, and returns the content as that file.
    def send_content(self, content: bytes, content_type: str) -> BinaryIO:
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        return io.BytesIO(content)

    # Prints nothing for a request.
    def log_message(self, message_format: str, *arguments: object) -> None:
        pass
