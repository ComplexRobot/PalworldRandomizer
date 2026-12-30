import type { FileAccess } from "../made-up-host/FileAccess.ts";
import { IsDesktop, type MadeUpSystem } from "../made-up-host/MadeUpSystem.ts";
import { FileNames } from "./QuestionFileNames.ts";

/** Something that the user or the system does during the questions. A file is its name in the folder of the files. */
export type Deed = {
    /** The system lets the app read and save the settings file, or refuses some of that. */
    readonly Kind: "SetAccess";

    /** The name of the settings file. */
    readonly File: string;

    /** What the system lets the app do. */
    readonly Access: FileAccess;
} | {
    /** Another program writes something else into the file, or removes it. */
    readonly Kind: "Replace" | "Remove";

    /** The file. */
    readonly File: string;
} | {
    /** The user drags the files over the page, or drops them there. */
    readonly Kind: "Drag" | "Drop";

    /** The files. */
    readonly Files: readonly string[];
} | {
    /** The user takes the dragged files off the page. */
    readonly Kind: "Leave";
} | {
    /** The user chooses the file in the next dialog, or cancels it for null. */
    readonly Kind: "PlanDialog";

    /** The file. */
    readonly File: string | null;
} | {
    /** The user chooses the file, which was dropped last, in the next dialog whose files Chromium remembers. */
    readonly Kind: "PickDropped";

    /** The file. */
    readonly File: string;
} | {
    /** The system refuses the icon of the Pal from now on. */
    readonly Kind: "LockIcon";
} | {
    /** .NET ends by itself. */
    readonly Kind: "EndDotNet";
};

/** Whether a test can do the deed on the system without the hand of a user. */
export function CanDo(system: MadeUpSystem, deed: Deed): boolean {
    const isBrowser = !IsDesktop(system);

    switch (deed.Kind) {
        case "SetAccess":
            // Only Linux gives a folder a small disk of its own without a file that holds it.
            return !isBrowser && (deed.Access !== "FullDisk" || system === "Linux");
        case "LockIcon":
        case "EndDotNet":
            return !isBrowser;
        case "PlanDialog":
            return isBrowser;
        case "PickDropped":
            return system === "Chromium";
        case "Drag":
        case "Drop":
            // Without a user, only Chromium gets a folder in a drop.
            return (system !== "Firefox" && system !== "Safari") || !deed.Files.includes(FileNames.Folder);
        case "Leave":
        case "Remove":
        case "Replace":
            return true;
    }
}