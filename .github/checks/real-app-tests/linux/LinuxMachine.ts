import Path from "node:path";
import { AppStateSaver } from "../driver/AppStateSaver.ts";
import type { IAppStart } from "../driver/IAppStart.ts";
import type { IMachine } from "../driver/IMachine.ts";
import type { RunningApp } from "../driver/RunningApp.ts";
import { WritePageScript } from "../driver/WritePageScript.ts";
import { LinuxApp } from "./LinuxApp.ts";
import { LinuxDragSource } from "./LinuxDragSource.ts";
import { LinuxScreen } from "./LinuxScreen.ts";
import { LinuxStateSource } from "./LinuxStateSource.ts";
import type { WindowManager } from "./WindowManager.ts";

/** What the checks on Linux use, by its path. */
interface ILinuxPaths {
    /** The program of the app. */
    readonly Program: string;

    /** The folder that tools.sh filled. */
    readonly Tools: string;

    /** An empty folder for the sessions. */
    readonly Sessions: string;
}

/** The screens on Linux: one with a window manager for the app with the input, and one for all others. */
export class LinuxMachine implements IMachine {
    /** IMachine. */
    public readonly HidesApps = true;

    /** IMachine. */
    public readonly Notes: readonly string[] = [];

    /** IMachine. */
    public readonly StateSaver: AppStateSaver;

    /** What Source gives. */
    private _source: LinuxDragSource;

    /** The screen of the app with the input. */
    private _screen: LinuxScreen;

    /** The screen of the other apps. */
    private readonly _apart: LinuxScreen;

    /** What manages the windows of the screen. */
    private readonly _manager: WindowManager;

    /** The paths. */
    private readonly _paths: ILinuxPaths;

    /** The file with the script of the probe. */
    private readonly _script: string;

    /** The number of starts so far. */
    private _starts = 0;

    /** Takes the screens. */
    private constructor(paths: ILinuxPaths, screen: LinuxScreen, apart: LinuxScreen, manager: WindowManager) {
        this._paths = paths;
        this.StateSaver = new AppStateSaver(new LinuxStateSource(paths.Program));
        this._screen = screen;
        this._apart = apart;
        this._manager = manager;
        this._script = WritePageScript(paths.Sessions);
        this._source = this.OpenSource();
    }

    /** Opens the screens, or none of them when one does not open. */
    public static async Open(paths: ILinuxPaths, manager: WindowManager): Promise<LinuxMachine> {
        const apart = await LinuxScreen.Open("None", paths.Sessions);

        try {
            return new LinuxMachine(paths, await LinuxScreen.Open(manager, paths.Sessions), apart, manager);
        } catch (error: unknown) {
            apart.Close();
            throw error;
        }
    }

    /** IMachine. */
    public get Source(): LinuxDragSource {
        return this._source;
    }

    /** IMachine. */
    public get ScreenOutput(): string {
        return `The screen with ${this._manager}:\n${this._screen.Output}\nThe screen of the other apps:\n${
            this._apart.Output}`;
    }

    /** IMachine. */
    public async Renew(): Promise<void> {
        this.Source.Close();
        this._screen.Close();
        this._screen = await LinuxScreen.Open(this._manager, this._paths.Sessions);
        this._source = this.OpenSource();
    }

    /** IMachine. No system of Linux opens anything below a pointer that rests. */
    public Rest(): Promise<void> {
        return Promise.resolve();
    }

    /** IMachine. */
    public Start(start: IAppStart): Promise<RunningApp> {
        return this.StartOn(this._screen, start, this._manager === "Mutter");
    }

    /** IMachine. No other program shows a window on the screen over that of the app. */
    public Uncover(): Promise<void> {
        return Promise.resolve();
    }

    /** IMachine. */
    public StartApart(start: IAppStart): Promise<RunningApp> {
        return this.StartOn(this._apart, start, false);
    }

    /** Ends the programs of the screens. */
    public Close(): void {
        this.Source.Close();
        this._screen.Close();
        this._apart.Close();
    }

    /** Opens the window of another program on the screen. */
    private OpenSource(): LinuxDragSource {
        return new LinuxDragSource(Path.join(this._paths.Tools, "DragSource"), this._screen.Environment,
            this._manager === "Mutter");
    }

    /** Starts the app on the screen. */
    private StartOn(screen: LinuxScreen, start: IAppStart, isUnderMutter: boolean): Promise<RunningApp> {
        const { User: user, Variables: variables } = start;
        this._starts++;
        return LinuxApp.Start({
            Program: this._paths.Program,
            Probe: Path.join(this._paths.Tools, "Probe.so"),
            Script: this._script,
            Socket: Path.join(this._paths.Sessions, `probe-${String(this._starts)}`),
            Environment: { ...screen.Environment, HOME: user.Home, XDG_DATA_HOME: user.AllApps, ...variables },
            IsUnderMutter: isUnderMutter,
            SaveFailed: start.SaveFailed,
        });
    }
}