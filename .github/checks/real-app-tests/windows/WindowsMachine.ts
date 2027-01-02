import Path from "node:path";
import { AppStateSaver } from "../driver/AppStateSaver.ts";
import { EndFailedStart } from "../driver/EndFailedStart.ts";
import type { IAppStart } from "../driver/IAppStart.ts";
import type { IMachine } from "../driver/IMachine.ts";
import { Limits } from "../driver/Limits.ts";
import { ProbeOrder } from "../driver/ProbeOrder.ts";
import type { RunningApp } from "../driver/RunningApp.ts";
import { RunTool } from "../driver/RunTool.ts";
import { LookFor } from "../driver/Waits.ts";
import { HelperOrder } from "./HelperOrder.ts";
import { SnapLayoutsKind } from "./SnapLayoutsKind.ts";
import { WindowsApp } from "./WindowsApp.ts";
import { WindowsHelper } from "./WindowsHelper.ts";
import { WindowsStateSource } from "./WindowsStateSource.ts";

/** The steps that let go of the left and the right button and of the keys Control and Shift. */
const _release = "u1 u3 K17 K16";

/** A point beside the window of the app and above the taskbar. */
const _restPoint = "1018,700";

/** The step that moves the pointer there. */
const _rest = `m${_restPoint}`;

/** The kinds of windows that Explorer shows as the desktop. */
const _desktopKinds: readonly string[] = ["SysListView32", "SHELLDLL_DefView", "WorkerW", "Progman"];

/** The kinds of the popups of Explorer: the snap layouts, and one that stayed open in the tests. */
const _popupKinds: readonly string[] = [SnapLayoutsKind, "Microsoft.UI.Content.PopupWindowSiteBridge"];

/** The one screen of a machine with Windows. */
export class WindowsMachine implements IMachine {
    /** IMachine. WebView2 opens on no other desktop than that of the user, so nothing can hide an app. */
    public readonly HidesApps = false;

    /** IMachine. */
    public readonly ScreenOutput = "";

    /** IMachine. */
    public readonly StateSaver: AppStateSaver;

    /** What Source gives. */
    private _source: WindowsHelper;

    /** What Notes gives. */
    private readonly _notes: string[] = [];

    /** The program of the app. */
    private readonly _program: string;

    /** The program of native/Windows/Helper.rs. */
    private readonly _helper: string;

    /** Starts the helper with the window of the drags from the folder that tools.sh filled. */
    public constructor(program: string, tools: string) {
        this._program = program;
        this._helper = Path.join(tools, "Helper.exe");
        this.StateSaver = new AppStateSaver(new WindowsStateSource(program, this._helper));
        this._source = new WindowsHelper(this._helper);
    }

    /** IMachine. */
    public get Source(): WindowsHelper {
        return this._source;
    }

    /** IMachine. */
    public get Notes(): readonly string[] {
        return this._notes;
    }

    /** IMachine. */
    public async Renew(): Promise<void> {
        // The old helper can hang or have ended, so nothing asks it for anything.
        this.Source.Close();
        this._source = new WindowsHelper(this._helper);
        await this.Source.Order(ProbeOrder.SendInput, _release);
        await this.Rest();
        await this.Source.Order(HelperOrder.SetScale, "0");
        await this.Source.Order(HelperOrder.SetContrast, "0");
    }

    /** IMachine. */
    public async Rest(): Promise<void> {
        await this.Source.Order(ProbeOrder.SendInput, _rest);
    }

    /** IMachine. */
    public async Start(start: IAppStart): Promise<RunningApp> {
        await this.Rest();
        const app = await WindowsApp.Start(this._program, this._helper, start);

        try {
            if (!start.IsUncoveredLater) {
                await this.Uncover(app);
            }
        } catch (error: unknown) {
            throw await EndFailedStart(app, start, error);
        }

        return app;
    }

    /** IMachine. Waits for the splash, and replaces an Explorer that covers the window. */
    public async Uncover(app: RunningApp): Promise<void> {
        await app.Phase("SplashShown");
        const above = await app.WindowsAbove();

        if (_popupKinds.some(kind => above.includes(kind))) {
            const note = `The driver replaced the Explorer of Windows, which covered the app: ${above}`;
            console.log(note);
            this._notes.push(note);
            await this.RenewExplorer();
        }

        // A user who opens the app gives it the keys. Windows can refuse them to an app that a program opens.
        if (!app.State.IsActive) {
            await app.BringToFront();
        }
    }

    /** IMachine. */
    public StartApart(start: IAppStart): Promise<RunningApp> {
        return WindowsApp.Start(this._program, this._helper, start);
    }

    /** Ends the helper. */
    public Close(): void {
        this.Source.Close();
    }

    /**
     * Starts a new Explorer. The old one can keep a popup open over the place where the apps open, which takes the
     * clicks there. On the machines of GitHub, Windows starts no new one by itself. A new one takes the front while it
     * starts, so this waits until it waits for input.
     */
    private async RenewExplorer(): Promise<void> {
        const { Errors: endErrors } = RunTool("taskkill", ["/F", "/IM", "explorer.exe"]);
        const { Errors: startErrors } = RunTool("powershell.exe", ["-NoProfile", "-Command",
            `(Start-Process explorer.exe -PassThru).WaitForInputIdle(${String(Limits.Step)})`], Limits.Load);
        await LookFor("the desktop of a new Explorer", async () =>
            _desktopKinds.includes(await this.Source.Order(HelperOrder.TellKind, _restPoint)),
        () => `The programs that replace it wrote: ${endErrors}${startErrors}`, Limits.Load);
    }
}