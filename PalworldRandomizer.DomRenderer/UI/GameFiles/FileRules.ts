import type { GameDataState } from "../Host/GameDataState.js";
import type { GameFileName } from "../Host/GameFileName.js";
import type { GameFilePair } from "../Host/GameFilePair.js";
import type { IGameFile } from "../Host/IGameFile.js";
import type { FileProblem } from "./FileProblem.ts";
import { GameFileNames, HasEnding } from "./GameFileNames.ts";
import type { IFileBox } from "./IFileBox.ts";
import type { IGameFilesState } from "./IGameFilesState.ts";
import type { Refusal } from "./Refusal.ts";

/** The boxes of a state. */
type Boxes = IGameFilesState["Boxes"];

/** A box before the app has read which file it kept. */
const _unreadBox: IFileBox = { File: null, IsLooking: true, Problem: null, IsNeeded: false, IsKept: true };

/** The state of an app that has not looked for the files yet. */
export function FirstState(): IGameFilesState {
    return {
        Boxes: { Archive: _unreadBox, Mappings: _unreadBox },
        Test: null,
        DraggedOver: null,
        IsNewTabNext: false,
    };
}

/** The state with the change to the box of the file. */
export function WithBox(state: IGameFilesState, name: GameFileName, change: Partial<IFileBox>): IGameFilesState {
    return { ...state, Boxes: { ...state.Boxes, [name]: { ...state.Boxes[name], ...change } } };
}

/**
 * What a look at a file changes in its box. The app needs a file when it cannot open it at its start, unless the
 * browser only waits for the permission, and until it can open one.
 */
export function AfterLook(problem: FileProblem | null, isStart: boolean): Partial<IFileBox> {
    const seen: Partial<IFileBox> = { IsLooking: false, Problem: problem };

    if (problem === null) {
        return { ...seen, IsNeeded: false };
    }

    return isStart && problem !== "NeedsPermission" ? { ...seen, IsNeeded: true } : seen;
}

/** The names of the files that wait for the permission of the user. */
export function NamesWithoutPermission(boxes: Boxes): readonly GameFileName[] {
    return GameFileNames.filter(name => boxes[name].Problem === "NeedsPermission");
}

/** Both files, or null unless the app can open both. */
export function OpenPair(boxes: Boxes): GameFilePair | null {
    const { Archive: archive, Mappings: mappings } = boxes;
    const canOpen = GameFileNames.every(name => !boxes[name].IsLooking && boxes[name].Problem === null);
    return canOpen && archive.File !== null && mappings.File !== null
        ? { Archive: archive.File, Mappings: mappings.File } : null;
}

/** Whether the app could not open a file at its start and still needs one. */
export function NeedsFile(boxes: Boxes): boolean {
    return GameFileNames.some(name => boxes[name].IsNeeded);
}

/** Whether each box holds a file. */
export function HasBothFiles(boxes: Boxes): boolean {
    return GameFileNames.every(name => boxes[name].File !== null);
}

/**
 * Whether the app has both files and gets the game data from them without a step of the user. The test of files that
 * the app can open begins as soon as it has looked at both. It waits by itself for .NET, unless .NET cannot run.
 */
export function IsLoadingGame({ Boxes: boxes, Test: test }: IGameFilesState): boolean {
    if (test === null) {
        return HasBothFiles(boxes) && GameFileNames.every(name => boxes[name].Problem === null);
    }

    switch (test.State?.Kind) {
        case undefined:
        case "Waiting":
        case "Testing":
        case "Loading":
        case "Ready":
            return true;
        case "Stopped":
        case "Refused":
        case "LoadingFailed":
            return false;
    }
}

/**
 * The files that a drop on the box puts into boxes, each with the name of its box. A single file goes into that box,
 * and each of several into the box for its ending, the first one when more have the same.
 */
export function DroppedFiles(files: readonly IGameFile[],
    target: GameFileName): readonly (readonly [GameFileName, IGameFile])[] {
    const [first, ...others] = files;

    if (first !== undefined && others.length === 0) {
        return [[target, first]];
    }

    return GameFileNames.flatMap(name => {
        const file = files.find(dropped => HasEnding(dropped.Text, name));
        return file === undefined ? [] : [[name, file] as const];
    });
}

/** The boxes after a refusal. A file that .NET could not open is as one that the app could not open itself. */
function AfterRefusal(boxes: Boxes, refusal: Refusal, isAsked: boolean): Boxes {
    const { Archive: archive, Mappings: mappings } = boxes;
    const unopened = AfterLook("Unopened", !isAsked);
    return {
        Archive: refusal.Archive === "Unopened" ? { ...archive, ...unopened } : archive,
        Mappings: refusal.Mappings === "Unopened" ? { ...mappings, ...unopened } : mappings,
    };
}

/**
 * The state after the host told how far the test is. Files that the user chose point to a new tab once they passed, and
 * no longer after a failure.
 */
export function WithProgress(state: IGameFilesState, progress: GameDataState): IGameFilesState {
    if (state.Test === null) {
        return state;
    }

    const told: IGameFilesState = { ...state, Test: { ...state.Test, State: progress } };

    switch (progress.Kind) {
        case "Refused":
            return { ...told, IsNewTabNext: false, Boxes: AfterRefusal(state.Boxes, progress, state.Test.IsAsked) };
        case "LoadingFailed":
            return { ...told, IsNewTabNext: false };
        case "Loading":
            return { ...told, IsNewTabNext: state.IsNewTabNext || state.Test.HasNewFile };
        case "Waiting":
        case "Stopped":
        case "Testing":
        case "Ready":
            return told;
    }
}