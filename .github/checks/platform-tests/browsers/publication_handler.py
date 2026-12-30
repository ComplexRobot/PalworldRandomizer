import http.server
from typing import BinaryIO

# The path that the publication is served under.
SUBPATH = "/PalworldRandomizer/"


# Answers a request for a file of the publication under SUBPATH, and with 404 for every other path. Keeps the path of
# every request in paths.
class PublicationHandler(http.server.SimpleHTTPRequestHandler):
    # The types that a browser requires of these files, which the registry of Windows can name otherwise.
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, ".css": "text/css",
        ".js": "text/javascript", ".wasm": "application/wasm"}

    # Answers the one request that the further arguments of the web server hold.
    def __init__(self, paths: list[str], *arguments: object, **options: object) -> None:
        self._paths = paths
        super().__init__(*arguments, **options)

    # Keeps the request's path and maps it into the publication before the handler of GET and HEAD reads the file.
    # Answers 404 when the path lies outside the subpath.
    def send_head(self) -> BinaryIO | None:
        self._paths.append(self.path)
        path = self.path.split("?", 1)[0]

        if not path.startswith(SUBPATH):
            self.send_error(404)
            return None

        self.path = "/" + self.path[len(SUBPATH):]
        return super().send_head()

    # Prints nothing for a request.
    def log_message(self, message_format: str, *arguments: object) -> None:
        pass
