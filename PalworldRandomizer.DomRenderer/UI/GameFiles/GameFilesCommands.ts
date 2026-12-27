import { createStore, type StoreApi } from "zustand/vanilla";
import type { FileDrag } from "../Host/FileDrag.js";
import type { GameDataState } from "../Host/GameDataState.js";
import type { GameFileName } from "../Host/GameFileName.js";
import type { IGameData } from "../Host/IGameData.js";
import type { IGameFile } from "../Host/IGameFile.js";
import type { IGameFiles } from "../Host/IGameFiles.js";
import type { ISettingsCommands } from "../Settings/ISettingsCommands.ts";
import type { FileProblem } from "./FileProblem.ts";
import {
    AfterLook, DroppedFiles, FirstState, NamesWithoutPermission, OpenPair, WithBox, WithProgress,
} from "./FileRules.ts";
import { GameFileNames } from "./GameFileNames.ts";
import type { IErrorTakers } from "./IErrorTakers.ts";
import type { IFileBox } from "./IFileBox.ts";
import type { IFileOffers } from "./IFileOffers.ts";
import type { IGameFilesCommands } from "./IGameFilesCommands.ts";
import type { IGameFilesState } from "./IGameFilesState.ts";
import { KeptFiles } from "./KeptFiles.ts";

/** The game files of one window. */
export class GameFilesCommands implements IGameFilesCommands {
    /** What the host offers. */
    public readonly Offers: IFileOffers;

    /** The files and their test. */
    private readonly _store: StoreApi<IGameFilesState> = createStore(FirstState);

    /** Chooses and checks files. */
    private readonly _host: IGameFiles;

    /** The files of the next session. */
    private readonly _kept: KeptFiles;

    /** Tests the files, or null where the host offers no test. */
    private readonly _data: IGameData | null;

    /** The settings, which hold the version of the game. */
    private readonly _settings: ISettingsCommands;

    /** What takes the errors of the host. */
    private readonly _errors: IErrorTakers;

    /** The number of looks at each file so far, of which only the last one counts. */
    private readonly _looks: Record<GameFileName, number> = { Archive: 0, Mappings: 0 };

    /** The files of the last session of which the app does not know yet whether it can open them. */
    private readonly _unseen = new Set<GameFileName>(GameFileNames);

    /** The text of the last error of each file that the app could not open, which the error log holds already. */
    private readonly _loggedErrors = new WeakMap<IGameFile, string>();

    /** What caused the test that begins as soon as the app can open both files, or null when none is due. */
    private _dueTest: "Start" | "User" | null = "Start";

    /** Whether the user sees the page, before which no test begins. */
    private _isPageShown = false;

    /** Whether the user chose a file from which no game data was loaded yet. */
    private _hasNewFile = false;

    /** Ends the present request for a test, after which it tells nothing more, or null without one. */
    private _endRequest: (() => void) | null = null;

    /** Keeps the host, the settings and what takes the errors. */
    public constructor(host: IGameFiles, data: IGameData | null, settings: ISettingsCommands, errors: IErrorTakers) {
        this.Offers = {
            TypedPaths: host.FileAt !== null,
            AllFilesSwitch: !host.HasAllFilesChoice,
            UnkeptFiles: host.ChooseUnkept !== null,
            Tests: data !== null,
        };
        this._host = host;
        this._kept = new KeptFiles(host, errors.Log);
        this._data = data;
        this._settings = settings;
        this._errors = errors;
    }

    /** The files and their test, which only the commands change. */
    public get State(): IGameFilesCommands["State"] {
        return this._store;
    }

    /** Brings back the files of the last session and looks at them. */
    public Start(): void {
        GameFileNames.forEach(name => {
            this.BringBack(name).catch(this._errors.Show);
        });
    }

    /** Notes that the user sees the page, and tests the files when the app can open both already. */
    public ShowPage(): void {
        this._isPageShown = true;
        this.TestWhenOpen();
    }

    /** Opens the dialog for the file and puts the chosen one into its box. Has to run during a click. */
    public Choose(name: GameFileName, showsAllFiles: boolean): void {
        this.TakeChoice(name, this._host.Choose(name, showsAllFiles));
    }

    /** Does the same with the dialog for files that the host cannot keep. */
    public ChooseUnkept(name: GameFileName): void {
        if (this._host.ChooseUnkept !== null) {
            this.TakeChoice(name, this._host.ChooseUnkept(name));
        }
    }

    /**
     * Puts the file at the typed path into the box, or empties the box for an empty text. Does nothing for the path
     * that the box holds already.
     */
    public Type(name: GameFileName, text: string): void {
        const path = text.trim();

        if (this._host.FileAt !== null && path !== (this.Box(name).File?.Text ?? "")) {
            this.Put(name, path === "" ? null : this._host.FileAt(path));
        }
    }

    /**
     * Takes a step of a drag with files over the box of the name, or null beside the boxes. Returns whether a drop
     * there does something.
     */
    public TakeDrag(drag: FileDrag, name: GameFileName | null): boolean {
        this.MarkBox(drag.Kind === "Over" ? name : null);

        if (drag.Kind === "Dropped" && name !== null) {
            DroppedFiles(drag.Files, name).forEach(([target, file]) => {
                this.Put(target, file);
            });
        }

        return name !== null;
    }

    /** Has the browser ask for the permission to read each file that waits for it. Has to run during a click. */
    public AskPermission(): void {
        const { Boxes: boxes } = this._store.getState();
        const files = NamesWithoutPermission(boxes).flatMap(name => boxes[name].File ?? []);
        this._dueTest = "User";
        this._host.AskPermission?.(files).catch(this._errors.Log).then(() => {
            NamesWithoutPermission(this._store.getState().Boxes).forEach(name => {
                this.LookAt(name);
            });
        }).catch(this._errors.Show);
    }

    /** Looks at the files in the boxes again and tests them. */
    public Test(): void {
        this.EndTest();
        this._dueTest = "User";
        GameFileNames.forEach(name => {
            this.LookAt(name);
        });
    }

    /** Notes that the user opened a new tab, to which nothing has to point any more. */
    public EndNewTabHint(): void {
        this._store.setState({ IsNewTabNext: false });
    }

    /** Marks the box over which the user drags files, or none. A move inside the same box changes nothing. */
    private MarkBox(name: GameFileName | null): void {
        if (name !== this._store.getState().DraggedOver) {
            this._store.setState({ DraggedOver: name });
        }
    }

    /** The box of the file. */
    private Box(name: GameFileName): IFileBox {
        return this._store.getState().Boxes[name];
    }

    /** Changes the box of the file. */
    private ChangeBox(name: GameFileName, change: Partial<IFileBox>): void {
        this._store.setState(state => WithBox(state, name, change));
    }

    /** Ends the test, which is about other files or an older look at them. */
    private EndTest(): void {
        this._endRequest?.();
        this._endRequest = null;
        this._store.setState({ Test: null });
    }

    /** Puts the file of the last session into the box, unless the user was faster. */
    private async BringBack(name: GameFileName): Promise<void> {
        const file = await this._kept.Read(name);

        if (this._unseen.has(name)) {
            this.ChangeBox(name, { File: file });
            this.LookAt(name);
        }
    }

    /** Puts the file that the user chose into the box, once the dialog closed. */
    private TakeChoice(name: GameFileName, choice: Promise<IGameFile | null>): void {
        choice.then(file => {
            if (file !== null) {
                this.Put(name, file);
            }
        }).catch(this._errors.Show);
    }

    /**
     * Puts the file into the box, or empties the box, and has the host keep the file. Looks at the file in the other
     * box too, which can have changed since the last look, unless the app is still bringing it back. The box keeps its
     * warning until the look at the new file, because the Tab key that ends a typed path gives the warning the focus.
     */
    private Put(name: GameFileName, file: IGameFile | null): void {
        this.EndTest();
        this._unseen.delete(name);
        this._dueTest = "User";
        this._hasNewFile = this._hasNewFile || file !== null;
        this.ChangeBox(name, { File: file, IsKept: true });
        this._kept.Keep(name, file).then(isKept => {
            if (file !== null && this.Box(name).File === file) {
                this.ChangeBox(name, { IsKept: isKept });
            }
        }).catch(this._errors.Show);
        GameFileNames.filter(target => !this.IsComingBack(target)).forEach(target => {
            this.LookAt(target);
        });
    }

    /** Whether the app is still bringing back the file of the last session or looking at it for the first time. */
    private IsComingBack(name: GameFileName): boolean {
        return this._unseen.has(name) && this.Box(name).IsLooking;
    }

    /** Looks at the file in the box. */
    private LookAt(name: GameFileName): void {
        this.Look(name).catch(this._errors.Show);
    }

    /**
     * Looks at the file in the box and tests both files when the app can open them. The box keeps the last answer until
     * then. Drops the answer after a newer look. The start is over for a file once the app knows more than that the
     * browser waits for the permission.
     */
    private async Look(name: GameFileName): Promise<void> {
        const look = ++this._looks[name];
        const { File: file } = this.Box(name);
        this.ChangeBox(name, { IsLooking: true });
        const problem = file === null ? "Empty" : await this.ProblemOf(file);

        if (look === this._looks[name]) {
            this.ChangeBox(name, AfterLook(problem, this._unseen.has(name)));

            if (problem !== "NeedsPermission") {
                this._unseen.delete(name);
            }

            this.TestWhenOpen();
        }
    }

    /** Why the app cannot open the file, or null when it can. Logs the error of the host, if any. */
    private async ProblemOf(file: IGameFile): Promise<FileProblem | null> {
        try {
            const answer = await this._host.Check(file);

            if (answer !== null && typeof answer === "object") {
                this.LogOnce(file, answer.Error);
                return answer.Obstacle;
            }

            this._loggedErrors.delete(file);
            return answer;
        } catch (error: unknown) {
            this.LogOnce(file, error);
            return "Unopened";
        }
    }

    /** Logs the error of the file, unless the last look at the file met the same one. */
    private LogOnce(file: IGameFile, error: unknown): void {
        const text = String(error);

        if (this._loggedErrors.get(file) !== text) {
            this._loggedErrors.set(file, text);
            this._errors.Log(error);
        }
    }

    /** Begins the test that is due once the user sees the page and the app can open both files. */
    private TestWhenOpen(): void {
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
            this._errors.Log(progress.Error);
        }
    }
}