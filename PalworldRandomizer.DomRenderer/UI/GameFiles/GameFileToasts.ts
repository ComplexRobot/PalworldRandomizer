import type { GameFileName } from "../Host/GameFileName.js";
import { TextOf, TextWith } from "../Texts/Texts.ts";
import type { IToastCommands } from "../Toasts/IToastCommands.ts";
import type { IToastContent } from "../Toasts/IToastContent.ts";
import { NamedToasts } from "../Toasts/NamedToasts.ts";
import type { FileProblem } from "./FileProblem.ts";
import { NamesWithoutPermission } from "./FileRules.ts";
import { DiskName, GameFileNames } from "./GameFileNames.ts";
import { IsOutOfDate, ProblemText, RefusalText } from "./GameFileTexts.ts";
import type { IFileBox } from "./IFileBox.ts";
import type { IFileTest } from "./IFileTest.ts";
import type { IGameFilesCommands } from "./IGameFilesCommands.ts";
import type { Refusal } from "./Refusal.ts";

/** The names of the toasts: one for each needed file, and those about the permission, a test and the game version. */
type ToastName = GameFileName | "Permission" | "Test" | "Version";

/** The toasts about the game files. */
type FileToasts = NamedToasts<ToastName>;

/** The toast for a file that the app needs. */
function NeededFile(name: GameFileName, problem: FileProblem): IToastContent {
    return {
        Title: texts => TextWith(texts, problem === "Empty" ? "FileEmptyTitle" : "FileNotOpenTitle", DiskName(name)),
        Text: texts => ProblemText(problem, name, texts),
        Important: true,
    };
}

/** The toast with the button that has the browser ask for the permission to read the files. */
function MissingPermission(files: IGameFilesCommands): IToastContent {
    return {
        Title: texts => TextOf(texts, "FilePermissionTitle"),
        Text: texts => TextOf(texts, "FilePermissionText"),
        Important: true,
        Actions: [{
            Name: texts => TextOf(texts, "AskPermissionButtonName"),

            /** Has the browser ask. */
            Run() {
                files.AskPermission();
            },
        }],
    };
}

/** The toast for files that did not pass. */
function RefusedFiles(refusal: Refusal): IToastContent {
    return {
        Title: texts => TextOf(texts, IsOutOfDate(refusal) ? "MappingsOutOfDateTitle" : "FilesRefusedTitle"),
        Text: texts => RefusalText(refusal, texts),
        Important: true,
    };
}

/** The toast for files that passed. New ones lead the user to a new tab. */
function PassedFiles(areNew: boolean): IToastContent {
    return {
        Title: texts => TextOf(texts, "FilesPassedTitle"),
        Text: texts => TextOf(texts, areNew ? "NewFilesPassedText" : "FilesPassedText"),
        Important: false,
    };
}

/** The toast for a loading that failed. */
function FailedLoading(): IToastContent {
    return {
        Title: texts => TextOf(texts, "GameDataFailedTitle"),
        Text: texts => TextOf(texts, "GameDataFailedText"),
        Important: true,
    };
}

/** The toast for a new version of the game. Until both files have passed, the mapping file can be too old for it. */
function NewVersion(version: string, hasPassed: boolean): IToastContent {
    return {
        Title: texts => TextOf(texts, "NewGameVersionTitle"),
        Text: texts => TextWith(texts, hasPassed ? "TestedGameVersionText" : "NewGameVersionText", version),
        Important: true,
    };
}

/** Whether the refusal says more than that a file could not be opened, which the toast for a needed file tells. */
function HasFailedFile(refusal: Refusal): boolean {
    return GameFileNames.some(name => refusal[name] === "Unreadable" || refusal[name] === "OutOfDate");
}

/** Shows the toast for a file that the app needs until the app can open one. */
function FollowBox(toasts: FileToasts, name: GameFileName, box: IFileBox, before: IFileBox): void {
    if (!box.IsNeeded) {
        toasts.Close(name);
    } else if (box.Problem !== null && !before.IsNeeded) {
        toasts.Show(name, NeededFile(name, box.Problem));
    } else if (box.Problem !== null) {
        toasts.Replace(name, NeededFile(name, box.Problem));
    }
}

/**
 * Tells the user of a version that differs from that of the last loading, unless the told versions hold it, and adds it
 * to them. Once both files have passed, the toast that shows from an earlier test advises nothing more.
 */
function TellVersion(toasts: FileToasts, toldVersions: Set<string>, test: IFileTest, version: string | null,
    hasPassed: boolean): void {
    if (version === null) {
        return;
    }

    const content = NewVersion(version, hasPassed);

    if (test.LastVersion !== "" && version !== test.LastVersion && !toldVersions.has(version)) {
        toldVersions.add(version);
        toasts.Show("Version", content);
    } else if (hasPassed) {
        toasts.Replace("Version", content);
    }
}

/** Tells the user what came out of a test that the user caused, and what is new after another one. */
function FollowTest(toasts: FileToasts, toldVersions: Set<string>, test: IFileTest | null): void {
    const progress = test?.State ?? null;

    if (test === null || progress === null) {
        toasts.Close("Test");
        return;
    }

    switch (progress.Kind) {
        case "Refused":
            if (test.IsAsked || HasFailedFile(progress)) {
                toasts.Show("Test", RefusedFiles(progress));
            }

            TellVersion(toasts, toldVersions, test, progress.GameVersion, false);
            break;
        case "Loading":
            if (test.IsAsked) {
                toasts.Show("Test", PassedFiles(test.HasNewFile));
            }

            TellVersion(toasts, toldVersions, test, progress.GameVersion, true);
            break;
        case "LoadingFailed":
            toasts.Show("Test", FailedLoading());
            break;
        case "Stopped":
            toasts.Close("Test");
            break;
        case "Waiting":
        case "Testing":
        case "Ready":
            break;
    }
}

/**
 * Shows the toasts about the game files from now on: one for each file that the app needs, one for the permission of
 * the browser, and those about the tests. They tell of each new version of the game once.
 */
export function ShowGameFileToasts(files: IGameFilesCommands, toasts: IToastCommands): void {
    const shown: FileToasts = new NamedToasts(toasts);
    const toldVersions = new Set<string>();
    files.State.subscribe((state, before) => {
        GameFileNames.filter(name => state.Boxes[name] !== before.Boxes[name]).forEach(name => {
            FollowBox(shown, name, state.Boxes[name], before.Boxes[name]);
        });
        const needsPermission = NamesWithoutPermission(state.Boxes).length > 0;

        if (!needsPermission) {
            shown.Close("Permission");
        } else if (NamesWithoutPermission(before.Boxes).length === 0) {
            shown.Show("Permission", MissingPermission(files));
        }

        if (state.Test?.State !== before.Test?.State) {
            FollowTest(shown, toldVersions, state.Test);
        }
    });
}