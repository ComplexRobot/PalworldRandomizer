import type { MadeUpSystem } from "./MadeUpSystem.ts";

/** The systems of the desktop app. */
const _desktop: readonly MadeUpSystem[] = ["Windows", "Linux", "Mac"];

/** The kinds of the states of an installation of .NET, which needs the server of Microsoft and changes the computer. */
const _installation: readonly string[] = [
    "Installing, Percent null", "Installing, Percent a number", "Installed", "ProgramFailed",
    ...["NoConnection", "BadAnswer", "WrongHash", "FullDisk", "NotSaved", "Unusable"].map(reason =>
        `Failed, Reason ${reason}`),
];

/**
 * The kinds of answers that no question can bring about, with the systems that have them: the choice in a dialog of the
 * system and the full screen of macOS, which need the hand of a user, and the installation of .NET. Chromium hands the
 * page no file of its first dialog without a user either. They belong to the tests that drive the real app.
 */
export const AnswersOfOtherTests: Readonly<Partial<Record<string, readonly MadeUpSystem[]>>> = {
    "GameFiles.Choose gives a file": [..._desktop, "Chromium"],
    "GameFiles.Choose gives null": _desktop,
    "Window.WatchFullScreen tells true": ["Mac"],
    ...Object.fromEntries(_installation.map(state => [`DotNet.Watch tells ${state}`, _desktop] as const)),
};