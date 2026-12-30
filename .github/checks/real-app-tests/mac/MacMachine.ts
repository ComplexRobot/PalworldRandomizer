import { writeFileSync } from "node:fs";
import Path from "node:path";
import type { IAppStart } from "../driver/IAppStart.ts";
import type { IMachine } from "../driver/IMachine.ts";
import { ReadPageScript } from "../driver/ReadPageScript.ts";
import { MacApp } from "./MacApp.ts";
import { MacDragSource } from "./MacDragSource.ts";

/** Where the checks find the app and their tools. */
interface IMacPaths {
    /** The program of the app. */
    readonly Program: string;

    /** The folder that mac_tools.sh filled. */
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
    public readonly Source: MacDragSource;

    /** Where the checks find the app and their tools. */
    private readonly _paths: IMacPaths;

    /** The file with the script of the probe. */
    private readonly _script: string;

    /** The number of starts so far. */
    private _starts = 0;

    /** Writes the script of the probe, and starts the program with the window of the drags. */
    public constructor(paths: IMacPaths) {
        this._paths = paths;
        this._script = Path.join(paths.Sockets, "PageScript.js");
        writeFileSync(this._script, ReadPageScript());
        this.Source = new MacDragSource(Path.join(paths.Tools, "DragSource"), _sourcePlace);
    }

    /** IMachine. */
    public async Start(start: IAppStart): Promise<MacApp> {
        const app = await this.Open(start, false);
        // An app that another program starts can stay behind the window that had the keys before.
        await app.BringToFront();
        return app;
    }

    /** IMachine. */
    public StartApart(start: IAppStart): Promise<MacApp> {
        return this.Open(start, true);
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
            Environment: { ...process.env, ...start.Variables },
            IsBehind: isBehind,
        });
    }
}