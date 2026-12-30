import { IsDesktop, type MadeUpSystem } from "../../made-up-host/MadeUpSystem.ts";
import type { Situation } from "../Situation.ts";
import type { IQuestion } from "./IQuestion.ts";
import { Until } from "./Waiting.ts";

/** The milliseconds after which an entry is late. */
const _limit = 5000;

/** A text for the error log with what a wrong encoding or a wrong end of an entry damages. */
const _logged = "Error: a question \u017B \uAC70\n    at the second line";

/** What the log says about the end of the .NET program. */
const _ended = "The .NET program of the app ";

/** What the one entry of a start holds in which something is wrong. */
const _entries: Readonly<Partial<Record<Situation, readonly string[]>>> = {
    FileForDotNet: ["failed to read directory"],
    HeldWebView: ["The app cannot remove", "lockfile"],
    CrashingDotNet: [_ended, "Unhandled exception", "MissingHook.dll", "   at "],
};

/** The question about the texts that the UI reports. */
export function ReportQuestion(): IQuestion {
    return {
        Name: "ReportError: the entries of two texts",
        Limit: _limit,

        /** Reports both texts and reads the log. */
        async Ask({ Host: host, Hand: hand }) {
            const before = await hand.ReadLog();
            host.ReportError(_logged);
            host.ReportError("second");
            let entries = await hand.ReadLog();

            while (entries.length < before.length + 2) {
                entries = await hand.ReadLog();
            }

            return entries.slice(before.length);
        },
    };
}

/** The question whether the host itself writes an entry with the parts, and that alone. */
function EntryQuestion(name: string, parts: readonly string[]): IQuestion {
    return {
        Name: `Log: ${name}`,
        Limit: _limit,
        Expected: [parts],

        /** Reads the entries that no text of ReportQuestion made. */
        async Ask({ Hand: hand }) {
            let entries: readonly string[] = [];
            await Until(async () => {
                entries = (await hand.ReadLog()).filter(entry => entry !== _logged && entry !== "second");
                return entries.length > 0;
            });
            return entries.map(entry => {
                const held = parts.filter(part => entry.includes(part));
                return held.length === parts.length ? held : entry;
            });
        },
    };
}

/** The question about the entry of a start in which something is wrong, where the host writes a known one. */
export function StartEntryQuestions(situation: Situation): readonly IQuestion[] {
    const parts = _entries[situation];
    return parts === undefined ? [] : [EntryQuestion("the one entry of the start", parts)];
}

/** The question about the entry after the end of the .NET program, which is the only one of the usual start. */
export function EndEntryQuestions(system: MadeUpSystem): readonly IQuestion[] {
    return !IsDesktop(system) ? []
        : [EntryQuestion("the one entry of the start, about the end of the .NET program", [_ended])];
}