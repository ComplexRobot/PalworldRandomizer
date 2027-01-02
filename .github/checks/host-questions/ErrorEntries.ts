import { ErrorLogEntryEnd } from "../../../PalworldRandomizer.DomRenderer/Renderer/ErrorLogEntryEnd.ts";

/** The time in UTC with which each entry of the error log starts. */
const _time = /^\d{4}-\d\d-\d\d \d\d:\d\d:\d\dZ\n/;

/** The entries in the text of an error log, each with its time. */
export function TimedEntries(log: string): readonly string[] {
    return log.split(ErrorLogEntryEnd).filter(entry => entry !== "");
}

/** The entries in the text of an error log. Each has to start with its time, which this leaves out. */
export function ErrorEntries(log: string): readonly string[] {
    return TimedEntries(log).map(entry =>
        _time.test(entry) ? entry.replace(_time, "") : `An entry without a time: ${entry}`);
}