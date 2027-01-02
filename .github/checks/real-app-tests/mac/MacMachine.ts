import Path from "node:path";
import { AppStateSaver } from "../driver/AppStateSaver.ts";
import { EndFailedStart } from "../driver/EndFailedStart.ts";
import type { IAppStart } from "../driver/IAppStart.ts";
import type { IMachine } from "../driver/IMachine.ts";
import { RunTool } from "../driver/RunTool.ts";
import { WritePageScript } from "../driver/WritePageScript.ts";
import { MacApp } from "./MacApp.ts";
import { MacDragSource } from "./MacDragSource.ts";
import { MacStateSource } from "./MacStateSource.ts";

/** Where the checks find the app and their tools. */
interface IMacPaths {
    /** The program of the app. */
    readonly Program: string;

    /** The folder with the files of native_part.sh. */
    readonly Tools: string;

    /** The folder for the sockets of the probes and their script. */
    readonly Sockets: string;
}

/** The place of the window with what is dragged: below the row of tabs, on the left edge of the screen. */
const _sourcePlace = [4, 60, 40] as const;

/** A Mac with its one screen. */
export class MacMachine implements IMachine {
    /** IMachine. */
    public readonly HidesApps = true;

    /** IMachine. */
    public readonly Notes: readonly string[] = [];

    /** IMachine. */
    public readonly Source: MacDragSource;

    /** IMachine. */
    public readonly ScreenOutput = "";

    /** IMachine. */
    public readonly StateSaver: AppStateSaver;

    /** Where the checks find the app and their tools. */
    private readonly _paths: IMacPaths;

    /** The file with the script of the probe. */
    private readonly _script: string;

    /** The program with the window of the drags. */
    private readonly _dragSource: string;

    /** Whether the next app has to release the mouse first. */
    private _mustRelease = false;

    /** The number of starts so far. */
    private _starts = 0;

    /** Writes the script of the probe, and starts the program with the window of the drags. */
    public constructor(paths: IMacPaths) {
        this._paths = paths;
        this.StateSaver = new AppStateSaver(new MacStateSource(paths.Program));
        this._script = WritePageScript(paths.Sockets);
        this._dragSource = Path.join(paths.Tools, "DragSource");
        this.Source = new MacDragSource(this._dragSource, _sourcePlace);
    }

    /** IMachine. */
    public async Start(start: IAppStart): Promise<MacApp> {
        const app = await this.Open(start, false);

        try {
            if (!start.MustOpenInFront) {
                // An app that another program starts can stay behind the window that had the keys before.
                await app.BringToFront();
            }

            if (this._mustRelease) {
                await app.Input([{ Up: 1 }]);
                this._mustRelease = false;
            }
        } catch (error: unknown) {
            throw await EndFailedStart(app, start, error);
        }

        return app;
    }

    /** IMachine. macOS has no Explorer. */
    public Uncover(): Promise<void> {
        return Promise.resolve();
    }

    /** IMachine. */
    public StartApart(start: IAppStart): Promise<MacApp> {
        return this.Open(start, true);
    }

    /**
     * IMachine. A failed check can leave the mouse pressed, and only an app can release it. It can also leave a message
     * of the app, such as the one about a page that hangs. The program of macOS that shows it keeps it over every
     * window when the app is killed.
     */
    public Renew(): Promise<void> {
        this._mustRelease = true;
        this.Source.Renew();
        RunTool("killall", ["-KILL", "UserNotificationCenter"]);
        return Promise.resolve();
    }

    /** IMachine. On macOS, a pointer that rests over the app opens nothing. */
    public Rest(): Promise<void> {
        return Promise.resolve();
    }

    /** Ends the program with the window of the drags. */
    public Close(): void {
        this.Source.Close();
    }

    /** Starts the app. */
    private Open(start: IAppStart, isBehind: boolean): Promise<MacApp> {
        const { Program: program, Tools: tools, Sockets: sockets } = this._paths;
        return MacApp.Start({
            Program: program,
            Probe: Path.join(tools, "MacProbe.dylib"),
            Script: this._script,
            Socket: Path.join(sockets, `${String(process.pid)}-${String(++this._starts)}`),
            Home: start.User.Home,
            DragSource: this._dragSource,
            Environment: { ...process.env, ...start.Variables },
            IsBehind: isBehind,
            SaveFailed: start.SaveFailed,
        });
    }
}