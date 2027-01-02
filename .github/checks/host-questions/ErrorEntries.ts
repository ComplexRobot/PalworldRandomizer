import { ErrorLogEntryEnd } from "../../../PalworldRandomizer.DomRenderer/Renderer/ErrorLogEntryEnd.ts";

/** The time in UTC with which each entry of the error log starts. */
const _time = /^\d{4}-\d\d-\d\d \d\d:\d\d:\d\dZ\n/;

/**
 * The number of characters of a full log in the browser version, which then drops the oldest ones. Does not come from
 * the app, because an entry that a wrong limit of the app cuts off would then pass.
 */
const _longestLog = 100_000;

/** The entries in the text of an error log, each with its time. */
export function TimedEntries(log: string): readonly string[] {
    return log.split(ErrorLogEntryEnd).filter(entry => entry !== "");
}

/**
 * The entries in the text of an error log, without the time with which each one has to start. Fails with the entry that
 * has none. Only the first entry of a full log may lack its time, which the browser version cuts off there.
 */
export function ErrorEntries(log: string): readonly string[] {
    return TimedEntries(log).map((entry, place) => {
        const isCut = place === 0 && log.length >= _longestLog;

        if (!isCut && !_time.test(entry)) {
            throw new Error(`An entry of the error log has no time:\n${entry}`);
        }

        return entry.replace(_time, "");
    });
}