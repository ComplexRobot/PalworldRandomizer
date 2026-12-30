import type { GameDataState } from "../../../PalworldRandomizer.DomRenderer/UI/Host/GameDataState.js";
import type { GameFilePair } from "../../../PalworldRandomizer.DomRenderer/UI/Host/GameFilePair.js";
import type { GameFileState } from "../../../PalworldRandomizer.DomRenderer/UI/Host/GameFileState.js";
import type { IGameData } from "../../../PalworldRandomizer.DomRenderer/UI/Host/IGameData.js";
import type { MadeUpDisk } from "./MadeUpDisk.ts";
import { type MadeUpFile, OwnFile } from "./MadeUpFile.ts";
import type { MadeUpIcons } from "./MadeUpIcons.ts";
import type { MadeUpItem } from "./MadeUpItem.ts";

/** Whether the made-up .NET runs, is still to come, or cannot run, did not start or ended. */
type DotNetAccess = "Running" | "Waiting" | "Stopped";

/** A request of the UI. */
interface IRequest {
    /** The files. */
    readonly Files: GameFilePair;

    /** The version of the game of the last loading, or empty before the first one. */
    readonly SavedGameVersion: string;

    /** Takes each state. */
    readonly Changed: (state: GameDataState) => void;
}

/** The state that the test of .NET gives the archive. */
function ArchiveState(item: MadeUpItem | null): GameFileState {
    if (item === null || item.Kind === "Folder" || item.Kind === "Locked") {
        return "Unopened";
    }

    return item.Kind === "Archive" ? "Passed" : "Unreadable";
}

/** The state that the test of .NET gives the mapping file beside an archive with the state. */
function MappingsState(item: MadeUpItem | null, archive: GameFileState): GameFileState {
    if (item === null || item.Kind === "Folder" || item.Kind === "Locked") {
        return "Unopened";
    }

    if (item.Kind !== "Mappings") {
        return "Unreadable";
    }

    if (archive !== "Passed") {
        return "NotTested";
    }

    return item.IsOld ? "OutOfDate" : "Passed";
}

/** The state of a file that the page tried to open for .NET, while another one or itself kept it from the test. */
function OpeningState(isOpen: boolean): GameFileState {
    return isOpen ? "NotTested" : "Unopened";
}

/** The test and the loading of the game files by a made-up .NET, which reads the made-up disk. */
export class MadeUpGameData implements IGameData {
    /** The disk with the files. */
    private readonly _disk: MadeUpDisk;

    /** Take the pictures of a loading. */
    private readonly _icons: MadeUpIcons;

    /** Whether the page can open the file for .NET. The desktop app hands .NET the path and opens no file itself. */
    private readonly _canOpen: (file: MadeUpFile) => boolean;

    /** The requests of the UI, in their order. */
    private readonly _requests: IRequest[] = [];

    /** Whether .NET runs. */
    private _access: DotNetAccess = "Waiting";

    /** The newest request, or null when the UI has none. */
    private _newest: IRequest | null = null;

    /** The states that .NET has not told yet for the newest request, or null when it does not work on one. */
    private _states: Iterator<GameDataState> | null = null;

    /** Whether each state waits for the test. */
    private _isHeld = false;

    /** Takes the disk with the files, what keeps the pictures of a loading, and whether the page can open a file. */
    public constructor(disk: MadeUpDisk, icons: MadeUpIcons, canOpen: (file: MadeUpFile) => boolean) {
        this._disk = disk;
        this._icons = icons;
        this._canOpen = canOpen;
    }

    /** The requests of the UI, in their order. */
    public get Requests(): readonly Readonly<Pick<IRequest, "Files" | "SavedGameVersion">>[] {
        return this._requests;
    }

    /** Has each state wait for a call of Next from now on, so that a test can look at the UI in between. */
    public Hold(): void {
        this._isHeld = true;
    }

    /** Tells the next state of the newest request. Throws when .NET has none to tell. */
    public Next(): void {
        if (!this.TellNext()) {
            throw new Error("The made-up .NET has no state to tell.");
        }
    }

    /** Ends the request before, and has .NET work on the new one, now or once it runs. */
    public Load(files: GameFilePair, savedGameVersion: string, changed: (state: GameDataState) => void): () => void {
        const request: IRequest = { Files: files, SavedGameVersion: savedGameVersion, Changed: changed };
        this._requests.push(request);
        this._newest = request;
        this.Begin(request);
        return () => {
            if (this._newest === request) {
                this._newest = null;
                this._states = null;
            }
        };
    }

    /** Notes whether .NET runs. A .NET that runs again starts over with the newest request. */
    public NoteDotNet(access: DotNetAccess): void {
        if (access !== this._access) {
            this._access = access;

            if (this._newest !== null) {
                this.Begin(this._newest);
            }
        }
    }

    /** Hands the request to .NET, or tells why that has to wait. */
    private Begin(request: IRequest): void {
        if (this._access !== "Running") {
            this._states = null;
            request.Changed({ Kind: this._access });
            return;
        }

        const states = this.StatesOf(request.Files);
        this._states = states;

        if (!this._isHeld) {
            queueMicrotask(() => {
                this.TellAll(states);
            });
        }
    }

    /** Tells the states to their end, or until the request ends. */
    private TellAll(states: Iterator<GameDataState>): void {
        let isTold = true;

        while (isTold) {
            isTold = this._states === states && this.TellNext();
        }
    }

    /** Tells the next state to the newest request. Returns whether .NET had one. */
    private TellNext(): boolean {
        const next = this._states?.next();

        if (next === undefined || next.done === true) {
            this._states = null;
            return false;
        }

        this._newest?.Changed(next.value);
        return true;
    }

    /** The states for the files. The page opens them first where it does so, and then .NET looks at them. */
    private *StatesOf(files: GameFilePair): Generator<GameDataState, void> {
        const isArchiveOpen = this._canOpen(OwnFile(files.Archive));
        const isMappingsOpen = this._canOpen(OwnFile(files.Mappings));

        if (isArchiveOpen && isMappingsOpen) {
            yield* this.WorkOn(files);
        } else {
            yield {
                Kind: "Refused", Archive: OpeningState(isArchiveOpen), Mappings: OpeningState(isMappingsOpen),
                GameVersion: null, Error: null,
            };
        }
    }

    /** The states that .NET tells about the files, which it looks at once it has told that the test began. */
    private *WorkOn(files: GameFilePair): Generator<GameDataState, void> {
        yield { Kind: "Testing" };
        const archive = this._disk.ItemAt(OwnFile(files.Archive).Path);
        const archiveState = ArchiveState(archive);
        const mappingsState = MappingsState(this._disk.ItemAt(OwnFile(files.Mappings).Path), archiveState);
        const version = archive?.Kind === "Archive" ? archive.GameVersion : null;

        if (archive?.Kind !== "Archive" || version === null || mappingsState !== "Passed") {
            yield {
                Kind: "Refused", Archive: archiveState, Mappings: mappingsState, GameVersion: version,
                Error: "A game file did not pass (made up).",
            };
            return;
        }

        yield { Kind: "Loading", GameVersion: version };

        if (archive.Game === null) {
            yield { Kind: "LoadingFailed", GameVersion: version, Error: "The loading failed (made up)." };
            return;
        }

        Object.entries(archive.Icons).forEach(([name, picture]) => {
            this._icons.Save(name, picture);
        });
        yield { Kind: "Ready", GameVersion: version, Lists: archive.Game };
    }
}