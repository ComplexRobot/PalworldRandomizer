import { writeFileSync } from "node:fs";
import Path from "node:path";
import type { IAppStart } from "../driver/IAppStart.ts";
import type { IMachine } from "../driver/IMachine.ts";
import { ReadPageScript } from "../driver/ReadPageScript.ts";
import type { RunningApp } from "../driver/RunningApp.ts";
import { LinuxApp } from "./LinuxApp.ts";
import { LinuxDragSource } from "./LinuxDragSource.ts";
import { LinuxScreen } from "./LinuxScreen.ts";

/** What the checks on Linux use, by its path. */
interface ILinuxPaths {
    /** The program of the app. */
    readonly Program: string;

    /** The folder with what linux_tools.sh compiled. */
    readonly Tools: string;

    /** An empty folder for the sessions. */
    readonly Sessions: string;
}

/** The screens on Linux: one with a window manager for the app with the input, and one for all others. */
export class LinuxMachine implements IMachine {
    /** IMachine. */
    public readonly Source: LinuxDragSource;

    /** IMachine. */
    public readonly HidesApps = true;

    /** The screen of the app with the input. */
    private readonly _screen: LinuxScreen;

    /** The screen of the other apps. */
    private readonly _apart: LinuxScreen;

    /** Whether Mutter manages the windows of the screen. */
    private readonly _isUnderMutter: boolean;

    /** The paths. */
    private readonly _paths: ILinuxPaths;

    /** The file with the script of the probe. */
    private readonly _script: string;

    /** The number of starts so far. */
    private _count = 0;

    /** Takes the screens. */
    private constructor(paths: ILinuxPaths, screen: LinuxScreen, apart: LinuxScreen, isUnderMutter: boolean) {
        this._paths = paths;
        this._screen = screen;
        this._apart = apart;
        this._isUnderMutter = isUnderMutter;
        this._script = Path.join(paths.Sessions, "PageScript.js");
        writeFileSync(this._script, ReadPageScript());
        this.Source = new LinuxDragSource(Path.join(paths.Tools, "DragSource"), screen.Environment);
    }

    /** Opens the screens. */
    public static async Open(paths: ILinuxPaths, manager: "xfwm4" | "Mutter"): Promise<LinuxMachine> {
        const [screen, apart] = await Promise.all([LinuxScreen.Open(manager, paths.Sessions),
            LinuxScreen.Open("None", paths.Sessions)]);
        return new LinuxMachine(paths, screen, apart, manager === "Mutter");
    }

    /** IMachine. */
    public Start(start: IAppStart): Promise<RunningApp> {
        return this.StartOn(this._screen, start, this._isUnderMutter);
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

    /** Starts the app on the screen. */
    private StartOn(screen: LinuxScreen, start: IAppStart, isUnderMutter: boolean): Promise<RunningApp> {
        const { User: user, Variables: variables } = start;
        this._count++;
        return LinuxApp.Start({
            Program: this._paths.Program,
            Probe: Path.join(this._paths.Tools, "Probe.so"),
            Script: this._script,
            Socket: Path.join(this._paths.Sessions, `probe-${String(this._count)}`),
            Environment: { ...screen.Environment, HOME: user.Home, XDG_DATA_HOME: user.AllApps, ...variables },
            IsUnderMutter: isUnderMutter,
        });
    }
}