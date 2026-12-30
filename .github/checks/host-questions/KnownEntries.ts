import { IsDesktop, type MadeUpSystem } from "../made-up-host/MadeUpSystem.ts";
import type { ILogEntries } from "./ILogEntries.ts";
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
    NoWorker: ["TypeError", "IsolationWorker.js"],
    UselessWorker: ["still not cross-origin isolated"],
    NoDotNet: ["TypeError", "module"],
    NoMemory: ["could not allocate memory"],
    BrokenDotNet: ["The made-up .NET does not start."],
};

/**
 * The entries of Chromium about the files that the page could not open for .NET: the two of the visit before, for which
 * the browser first needs the permission of the user, and the archive that a question removes. The other browsers hand
 * the page a file that .NET reads itself.
 */
const _unopened: readonly (readonly string[])[] = [["NotAllowedError"], ["NotAllowedError"], ["NotFoundError"]];

/**
 * What the app logs when it removes the file of a .NET program that crashed before its first answer, and Windows still
 * holds that file. The app then goes on, and its next start uses the file again.
 */
const _heldProgram: readonly string[] = ["The app cannot remove", "\\Program\\", "(os error 32)"];

/** The entry that the host itself writes in the start, as the texts that it holds, or null when it writes none. */
export function HostEntry(system: MadeUpSystem, situation: Situation): readonly string[] | null {
    if (situation === "Usual" && IsDesktop(system)) {
        return [`${_ended}${system === "Windows" ? "ended with the exit code" : "was ended by the signal"}`];
    }

    return _entries[situation] ?? null;
}

/** The entries of the error log after the start. */
export function KnownEntries(system: MadeUpSystem, situation: Situation): ILogEntries {
    const entry = HostEntry(system, situation);
    return {
        Expected: [
            ...situation === "Usual" ? LoggedTexts.map(text => [text]) : [],
            ...situation === "Usual" && system === "Chromium" ? _unopened : [], ...entry === null ? [] : [entry],
        ],
        Possible: situation === "CrashingDotNet" && system === "Windows" ? [_heldProgram] : [],
    };
}