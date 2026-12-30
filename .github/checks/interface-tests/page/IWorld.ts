import type { MadeUpHost } from "../../made-up-host/MadeUpHost.ts";
import type { MadeUpSystem } from "../../made-up-host/MadeUpSystem.ts";

/** What the app finds when it starts. */
export interface IWorld {
    /** The width and the height of the window in pixels. */
    readonly Size: readonly [number, number];

    /** The text size of the browser in pixels. */
    readonly TextSize: number;

    /** Whether the system has a contrast theme. */
    readonly HasContrast: boolean;

    /** Where the app runs: in the desktop app on a system, or in a browser. */
    readonly Host: MadeUpSystem;

    /** The system that a browser names. The desktop app names its own. */
    readonly System: "Windows" | "Mac";

    /** The language that the user chose before: English or the made-up German. */
    readonly Language: "en" | "de";

    /** The texts of further saved files by their names. That of the settings of the app replaces the usual one. */
    readonly Files: Readonly<Record<string, string>>;

    /** The game whose files the user chose on an earlier visit: a small or a large one, or null for a first visit. */
    readonly Game: "Small" | "Large" | null;

    /** Whether a browser asks for the permission to read the files that it remembers, and got none for every visit. */
    readonly AsksPermission: boolean;

    /** Changes the host before the app starts. */
    readonly Prepare: (host: MadeUpHost) => void;
}