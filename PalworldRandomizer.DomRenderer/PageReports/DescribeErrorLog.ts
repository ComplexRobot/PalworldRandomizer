import { ErrorLogEntryEnd } from "../Renderer/ErrorLogEntryEnd.ts";

/** The most entries of each part of the log that the text names, because the browser limits the length of a message. */
const _mostEntries = 20;

/** The most characters of the text of an entry. */
const _textLength = 200;

/** The time and the first line of each entry in the part of the log, without the stack that can follow it. */
function EntriesIn(part: string): readonly string[] {
    return part.split(ErrorLogEntryEnd).filter(entry => entry.trim() !== "").map(entry => {
        const [time = "", text = ""] = entry.trim().split("\n");
        return `${time} ${text.slice(0, _textLength)}`;
    });
}

/** The number of the entries in the part of the log, whose place the words name, and the newest of them. */
function LinesOf(part: string, place: "before" | "after"): readonly string[] {
    const entries = EntriesIn(part);
    return [
        `Entries of the error log from ${place} the start of the report script: ${String(entries.length)}`,
        ...entries.slice(-_mostEntries),
    ];
}

/**
 * Tells the tests after a failure what the app has saved in its error log. The reports leave out what the log held when
 * the report script started, so the text tells those entries from the later ones. The times of the load of the page and
 * of that start, in milliseconds since 1970, tell whether this page can have written an entry before the start.
 */
export function DescribeErrorLog(log: string, lengthAtStart: number, loaded: number, started: number): string {
    return [
        `The page loaded at ${new Date(loaded).toISOString()}, and its report script started at `
        + `${new Date(started).toISOString()}.`,
        ...LinesOf(log.slice(0, lengthAtStart), "before"),
        ...LinesOf(log.slice(lengthAtStart), "after"),
    ].join("\n");
}