import Path from "node:path";

/** The type of a file for a browser, by its extension. */
const _types: Readonly<Partial<Record<string, string>>> = {
    ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".ico": "image/x-icon",
    ".json": "application/json", ".wasm": "application/wasm", ".png": "image/png", ".ttf": "font/ttf",
};

/** The type of the file of the name, as a web server names it to a browser. */
export function ContentTypeOf(name: string): string {
    return _types[Path.extname(name)] ?? "application/octet-stream";
}