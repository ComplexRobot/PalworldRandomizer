import type { StoreApi } from "zustand/vanilla";
import type { GameDataState } from "../Host/GameDataState.js";
import type { IGameData } from "../Host/IGameData.js";
import type { ISettingsCommands } from "../Settings/ISettingsCommands.ts";
import { OpenPair, WithProgress } from "./FileRules.ts";
import type { IErrorTakers } from "./IErrorTakers.ts";
import type { IGameFilesState } from "./IGameFilesState.ts";

/** The tests of the files in the boxes of one window, of which at most one goes on. */
export class FileTests {
    /** The files and their test. */
    private readonly _store: StoreApi<IGameFilesState>;

    /** Tests the files, or null where the host offers no test. */
    private readonly _data: IGameData | null;

    /** The settings, which hold the version of the game. */
    private readonly _settings: ISettingsCommands;

    /** Logs the error of a failed test. */
    private readonly _log: IErrorTakers["Log"];

    /** What caused the test that begins as soon as the app can open both files, or null when none is due. */
    private _dueTest: "Start" | "User" | null = "Start";

    /** Whether the user sees the page, before which no test begins. */
    private _isPageShown = false;

    /** Whether the user chose a file from which no game data was loaded yet. */
    private _hasNewFile = false;

    /** Ends the present request for a test, after which it tells nothing more, or null without one. */
    private _endRequest: (() => void) | null = null;

    /** Keeps the state of the files, the host's test, the settings and the log. The test of the start is due. */
    public constructor(store: StoreApi<IGameFilesState>, data: IGameData | null, settings: ISettingsCommands,
        log: IErrorTakers["Log"]) {
        this._store = store;
        this._data = data;
        this._settings = settings;
        this._log = log;
    }

    /** Notes that the user sees the page, and tests the files when the app can open both already. */
    public ShowPage(): void {
        this._isPageShown = true;
        this.TestWhenOpen();
    }

    /** Notes that the user chose a file. */
    public NoteNewFile(): void {
        this._hasNewFile = true;
    }

    /** Notes that the user caused a test, which begins after the next look at which the app can open both files. */
    public Ask(): void {
        this._dueTest = "User";
    }

    /** Ends the test, which is about other files or an older look at them. */
    public End(): void {
        this._endRequest?.();
        this._endRequest = null;
        this._store.setState({ Test: null });
    }

    /** Begins the test that is due once the user sees the page and the app can open both files. */
    public TestWhenOpen(): void {
        const files = OpenPair(this._store.getState().Boxes);

        if (this._data === null || this._dueTest === null || !this._isPageShown || files === null) {
            return;
        }

        const { GameVersion: lastVersion } = this._settings.State.getState();
        const isAsked = this._dueTest === "User";
        this._store.setState({
            Test: { State: null, IsAsked: isAsked, HasNewFile: this._hasNewFile, LastVersion: lastVersion },
        });
        this._dueTest = null;
        this._endRequest = this._data.Load(files, lastVersion, state => {
            this.TakeProgress(state);
        });
    }

    /** Takes how far the test is, saves the version of the game after a loading and logs the error of a failure. */
    private TakeProgress(progress: GameDataState): void {
        this._store.setState(state => WithProgress(state, progress));

        if (progress.Kind === "Ready") {
            this._hasNewFile = false;
            this._settings.NoteGameVersion(progress.GameVersion);
        } else if ("Error" in progress && progress.Error !== null) {
            this._log(progress.Error);
        }
    }
}