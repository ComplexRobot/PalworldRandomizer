import { readFileSync } from "node:fs";
import { SourceMap, type SourceMapPayload } from "node:module";
import Path from "node:path";

/** The part of a path that leads from the folder of the bundle up to that of the renderer. */
const _wayUp = /^(?:\.\.\/)+/;

/** The path of a module with a row and a column in it, as a line of a stack names it. */
const _place = /[^\s()]*:(\d+):(\d+)/;

/** Whether the value is a source map. */
function IsSourceMap(value: unknown): value is SourceMapPayload {
    return typeof value === "object" && value !== null && "mappings" in value;
}

/** Names places in the source files instead of those in the bundle, which has a source map beside it. */
export function WithSourcePlaces(text: string, bundle: string): string {
    const content: unknown = JSON.parse(readFileSync(`${bundle}.map`, "utf8"));

    if (!IsSourceMap(content)) {
        throw new Error(`${Path.basename(bundle)}.map is no source map.`);
    }

    const map = new SourceMap(content);
    const lines = text.split("\n").map(line => line.includes(Path.basename(bundle))
        ? line.replace(_place, (place, row: string, column: string) => {
            const entry = map.findEntry(Number(row) - 1, Number(column) - 1);
            return "originalSource" in entry
                ? `${entry.originalSource.replace(_wayUp, "")}:${String(entry.originalLine + 1)}` : place;
        }) : line);
    return lines.join("\n");
}