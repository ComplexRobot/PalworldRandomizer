import { IsDesktop, type MadeUpSystem } from "../made-up-host/MadeUpSystem.ts";

/**
 * What a start of the app can meet. In the usual one, everything is in order, and the host gets all questions. In each
 * other one something is wrong, and the host gets only the questions whose answers that changes.
 */
export const Situations = [
    /** Everything is in order. */
    "Usual",
    /** The user starts the app for the first time, so it finds no file of its own. */
    "FirstStart",
    /** The answer of the page to a question of the desktop host, whether it still runs, gets lost. */
    "LostAnswer",
    /** A file lies in the place of the folder with the .NET that the desktop app installed. */
    "FileForDotNet",
    /** The system does not remove a file in the first folder of the web views of the desktop app. */
    "HeldWebView",
    /** The .NET program of the desktop app crashes at its start. */
    "CrashingDotNet",
    /** The browser cannot load the script of the service worker that .NET needs. */
    "NoWorker",
    /** The service worker does not make the page cross-origin isolated. */
    "UselessWorker",
    /** The browser cannot load .NET. */
    "NoDotNet",
    /** The browser refuses the memory that .NET needs. The script of .NET that the page gets says so. */
    "NoMemory",
    /** .NET fails at its start. The script of .NET that the page gets does so. */
    "BrokenDotNet",
] as const;

/** What a start of the app meets. */
export type Situation = (typeof Situations)[number];

/** The situations of the desktop app. */
const _desktop: readonly Situation[] =
    ["Usual", "FirstStart", "LostAnswer", "FileForDotNet", "HeldWebView", "CrashingDotNet"];

/** The situations of the browser version. */
const _browser: readonly Situation[] =
    ["Usual", "FirstStart", "NoWorker", "UselessWorker", "NoDotNet", "NoMemory", "BrokenDotNet"];

/** The situations on the system. macOS shows a message about a program that crashes, which needs the hand of a user. */
export function SituationsOn(system: MadeUpSystem): readonly Situation[] {
    return !IsDesktop(system) ? _browser
        : _desktop.filter(situation => system !== "Mac" || situation !== "CrashingDotNet");
}