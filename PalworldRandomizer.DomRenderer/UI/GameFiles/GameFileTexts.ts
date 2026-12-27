import type { GameDataState } from "../Host/GameDataState.js";
import type { GameFileName } from "../Host/GameFileName.js";
import type { GameFileState } from "../Host/GameFileState.js";
import { TextOf, type Texts, TextWith } from "../Texts/Texts.ts";
import type { FileProblem } from "./FileProblem.ts";
import { HasBothFiles, NeedsPermission } from "./FileRules.ts";
import { DiskName, GameFileNames } from "./GameFileNames.ts";
import type { IFileBox } from "./IFileBox.ts";
import type { IGameFilesState } from "./IGameFilesState.ts";
import type { Refusal } from "./Refusal.ts";

/** Why the app cannot open the file, and what the user can do. */
export function ProblemText(problem: FileProblem, name: GameFileName, texts: Texts): string {
    return TextWith(texts, `File${problem}Text`, DiskName(name));
}

/** What Setup says below the box of the file: that the user has to choose the file again, now or later, or null. */
export function NoteText(box: IFileBox, name: GameFileName, texts: Texts): string | null {
    if (box.Problem === "Changed") {
        return ProblemText(box.Problem, name, texts);
    }

    return box.IsKept ? null : TextWith(texts, "FileNotKeptText", DiskName(name));
}

/**
 * Why the app cannot open the file, as a screen reader tells it beside the note, or null. The text goes while the app
 * looks at the file, so that the screen reader tells the same reason again for another file, and when the note says it.
 */
export function SpokenReason(box: IFileBox, name: GameFileName, texts: Texts): string | null {
    const reason = box.Problem === null || box.IsLooking ? null : ProblemText(box.Problem, name, texts);
    return reason === NoteText(box, name, texts) ? null : reason;
}

/** What the test found out about the file, and what the user can do. */
function FileStateText(state: GameFileState, name: GameFileName, texts: Texts): string {
    switch (state) {
        case "Passed":
            return TextWith(texts, "FilePassedText", DiskName(name));
        case "NotTested":
            return TextWith(texts, "FileNotTestedText", DiskName(name));
        case "Unopened":
            return ProblemText(state, name, texts);
        case "Unreadable":
            return TextOf(texts, `${name}UnreadableText`);
        case "OutOfDate":
            return TextOf(texts, "MappingsOutOfDateText");
    }
}

/** Whether the mapping file read but did not fit the archive, for which either file can be the cause. */
export function IsOutOfDate(refusal: Refusal): boolean {
    return refusal.Mappings === "OutOfDate";
}

/**
 * Which file passed the test, which failed and what the user can do, with a line for each file. One text for both says
 * so when the mapping file looks out of date.
 */
export function RefusalText(refusal: Refusal, texts: Texts): string {
    return IsOutOfDate(refusal) ? FileStateText("OutOfDate", "Mappings", texts)
        : GameFileNames.map(name => FileStateText(refusal[name], name, texts)).join("\n");
}

/** What Setup says about the files while no test is about them. */
function BoxesText(boxes: IGameFilesState["Boxes"], texts: Texts): string {
    if (GameFileNames.some(name => boxes[name].IsLooking)) {
        return TextOf(texts, "FilesLookingText");
    }

    if (NeedsPermission(boxes)) {
        return TextOf(texts, "FilesNeedPermissionText");
    }

    if (GameFileNames.every(name => boxes[name].Problem === null)) {
        return TextOf(texts, "FilesTestingText");
    }

    return TextOf(texts, HasBothFiles(boxes) ? "FilesTestAgainText" : "FilesNotOpenText");
}

/** What Setup says about how far the test of the files or the loading of the game data is. */
function ProgressText(progress: GameDataState, texts: Texts): string {
    switch (progress.Kind) {
        case "Waiting":
        case "Stopped":
        case "Testing":
        case "Loading":
            return TextOf(texts, `Files${progress.Kind}Text`);
        case "Refused":
            return RefusalText(progress, texts);
        case "Ready":
            return TextWith(texts, "FilesReadyText", progress.GameVersion);
        case "LoadingFailed":
            return TextOf(texts, "GameDataFailedText");
    }
}

/** What Setup says about the game files. */
export function StatusText(state: IGameFilesState, texts: Texts): string {
    return state.Test === null ? BoxesText(state.Boxes, texts)
        : ProgressText(state.Test.State ?? { Kind: "Testing" }, texts);
}