import { IsDesktop, type MadeUpSystem } from "../made-up-host/MadeUpSystem.ts";
import type { Situation } from "./Situation.ts";

/** What the log says about the end of the .NET program of the desktop app. */
const _ended = "The .NET program of the app ";

/**
 * The texts that a question has the usual start add to the error log. The first one has what a wrong encoding or a
 * wrong end of an entry damages.
 */
export const LoggedTexts = ["Error: a question \u017B \uAC70\n    at its end", "Error: the next question"] as const;

/** What the one entry of a start holds in which something is wrong. */
const _entries: Readonly<Partial<Record<Situation, readonly string[]>>> = {
    FileForDotNet: ["failed to read directory"],
    HeldWebView: ["The app cannot remove", "lockfile"],
    CrashingDotNet: [_ended, "Unhandled exception", "MissingHook.dll", "   at "],
    NoWorker: ["WorkerFailed"],
    UselessWorker: ["NotIsolated"],
    NoDotNet: ["dotnet.js"],
    NoMemory: ["could not allocate memory"],
    BrokenDotNet: ["The made-up .NET does not start."],
};

/** The entry that the host itself writes in the start, as the texts that it holds, or null when it writes none. */
export function HostEntry(system: MadeUpSystem, situation: Situation): readonly string[] | null {
    if (situation === "Usual" && IsDesktop(system)) {
        return [`${_ended}${system === "Windows" ? "ended with the exit code" : "was ended by the signal"}`];
    }

    return _entries[situation] ?? null;
}

/** Each entry that the error log has to hold after the start, as the texts that it holds. */
export function ExpectedEntries(system: MadeUpSystem, situation: Situation): readonly (readonly string[])[] {
    const entry = HostEntry(system, situation);
    return [...situation === "Usual" ? LoggedTexts.map(text => [text]) : [], ...entry === null ? [] : [entry]];
}