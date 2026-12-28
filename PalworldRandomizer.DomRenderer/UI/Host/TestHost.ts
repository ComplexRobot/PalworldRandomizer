import Assert from "node:assert/strict";
import { TestIconFiles } from "../Icons/TestIconFiles.ts";
import type { DragListener } from "./DragListener.js";
import type { GameDataState } from "./GameDataState.js";
import type { GameFilePair } from "./GameFilePair.js";
import type { IFileDrags } from "./IFileDrags.js";
import type { IGameData } from "./IGameData.js";
import type { IGameFiles } from "./IGameFiles.js";
import type { IHostWindow } from "./IHostWindow.js";
import type { IUIHost } from "./IUIHost.js";

/**
 * Makes a window whose buttons the UI draws and that adds each command it gets to the list. The changes take the place
 * of its own members.
 */
export function TestWindow(asked: string[], changes: Partial<IHostWindow> = {}): IHostWindow {
    return {
        Buttons: "Drawn",
        NeedsEdgeCursors: false,
        SetTitle: title => asked.push(`Title ${title}`),
        Minimize: () => asked.push("Minimize"),
        ToggleMaximized: () => asked.push("ToggleMaximized"),
        Close: () => asked.push("Close"),
        WatchFullScreen: () => () => undefined,
        WatchMaximized: () => () => undefined,
        StartMove: press => asked.push(`Move ${press.type}`),
        ...changes,
    };
}

/** A choice of the game files that a test plans. */
interface ITestGameFiles extends IGameFiles {
    /** Each file to keep and each dialog that the UI asked for, in their order. */
    readonly Asked: readonly string[];

    /** The drags that the host of these files offers. */
    readonly Drags: IFileDrags;

    /** Tells the UI the step of a drag, and returns whether it has a box there. */
    readonly Drag: DragListener;
}

/**
 * Makes a choice of the game files that has none from an earlier session, lets the user type paths and can open and
 * keep every file. Its dialog offers all files, and the user cancels it. The changes take the place of its own members.
 */
export function TestGameFiles(changes: Partial<IGameFiles> = {}): ITestGameFiles {
    const asked: string[] = [];
    const listeners: DragListener[] = [];
    return {
        Asked: asked,
        Drags: { Watch: changed => listeners.push(changed) },
        Drag: drag => listeners.map(changed => changed(drag)).includes(true),
        HasAllFilesChoice: true,
        ReadKept: () => Promise.resolve(null),

        /** Notes the file. */
        Keep(name, file) {
            asked.push(`Keep ${name} ${file?.Text ?? "none"}`);
            return Promise.resolve(true);
        },
        Check: () => Promise.resolve(null),

        /** Notes the dialog. */
        Choose(name, showsAllFiles) {
            asked.push(`Choose ${name}${showsAllFiles ? " among all files" : ""}`);
            return Promise.resolve(null);
        },
        ChooseUnkept: null,
        FileAt: path => ({ Text: path }),
        AskPermission: null,
        ...changes,
    };
}

/** A request for the test of the game files. */
interface ITestRequest {
    /** The files. */
    readonly Files: GameFilePair;

    /** The version of the last loading. */
    readonly SavedGameVersion: string;

    /** Tells the UI the state. */
    readonly Tell: (state: GameDataState) => void;

    /** Whether the UI ended the request. */
    IsEnded: boolean;
}

/** A .NET whose states a test tells. */
interface ITestGameData extends IGameData {
    /** The requests of the UI, in their order. */
    readonly Requests: readonly ITestRequest[];
}

/** Makes a .NET that notes each request and leaves its states to the test. */
export function TestGameData(): ITestGameData {
    const requests: ITestRequest[] = [];
    return {
        Requests: requests,

        /** Notes the request. */
        Load(files, savedGameVersion, changed) {
            const request: ITestRequest = {
                Files: files, SavedGameVersion: savedGameVersion, Tell: changed, IsEnded: false,
            };
            requests.push(request);
            return () => {
                request.IsEnded = true;
            };
        },
    };
}

/** What a test changes of the host. */
interface IHostChanges extends Partial<IUIHost> {
    /** The choice of the game files, whose drags the host offers too. */
    readonly GameFiles?: ITestGameFiles;
}

/**
 * Makes the host of a browser that lets .NET run and offers no game files, which fails the test on an error. The
 * changes take the place of its own members.
 */
export function TestHost(changes: IHostChanges = {}): IUIHost {
    return {
        Window: null, DotNet: null, DotNetStart: null, Settings: null, RandomizerSettings: null,
        ReleasedSettings: null, GameFiles: null, GameData: null, Icons: new TestIconFiles(),
        FileDrags: changes.GameFiles?.Drags ?? null, ReportError: Assert.fail, ...changes,
    };
}