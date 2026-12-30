import Path from "node:path";
import type { IAppStart } from "../driver/IAppStart.ts";
import type { IMachine } from "../driver/IMachine.ts";
import type { RunningApp } from "../driver/RunningApp.ts";
import { WindowsApp } from "./WindowsApp.ts";
import { WindowsHelper } from "./WindowsHelper.ts";

/** The one screen of a machine with Windows. */
export class WindowsMachine implements IMachine {
    /** IMachine. */
    public readonly Source: WindowsHelper;

    /** IMachine. WebView2 opens on no other desktop than that of the user, so nothing can hide an app. */
    public readonly HidesApps = false;

    /** The program of the app. */
    private readonly _program: string;

    /** The program of Helper.c. */
    private readonly _helper: string;

    /** Starts the helper with the window of the drags from the folder that windows_tools.sh filled. */
    public constructor(program: string, tools: string) {
        this._program = program;
        this._helper = Path.join(tools, "Helper.exe");
        this.Source = new WindowsHelper(this._helper);
    }

    /** IMachine. */
    public async Start(start: IAppStart): Promise<RunningApp> {
        const app = await WindowsApp.Start(this._program, this._helper, start);
        await app.Phase("SplashShown");

        // A user who opens the app gives it the keys. Windows can refuse them to an app that a program opens.
        if (!app.State.IsActive) {
            await app.BringToFront();
        }

        // Lets go of what a check that failed can still hold.
        await app.Input([{ Up: 1 }, { Up: 2 }, { Release: "Control" }, { Release: "Shift" }]);
        return app;
    }

    /** IMachine. */
    public StartApart(start: IAppStart): Promise<RunningApp> {
        return WindowsApp.Start(this._program, this._helper, start);
    }

    /** Ends the helper. */
    public Close(): void {
        this.Source.Close();
    }
}