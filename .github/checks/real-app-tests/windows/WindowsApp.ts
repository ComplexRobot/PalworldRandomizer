import { type ChildProcess, spawn } from "node:child_process";
import { createInterface } from "node:readline";
import { HasCode } from "../driver/HasCode.ts";
import type { IAppStart } from "../driver/IAppStart.ts";
import type { ICommand } from "../driver/ICommand.ts";
import type { InputStep } from "../driver/InputStep.ts";
import type { IProcess } from "../driver/IProcess.ts";
import { Limits } from "../driver/Limits.ts";
import { OrderOfStep } from "../driver/OrderOfStep.ts";
import { ReadPageScript } from "../driver/ReadPageScript.ts";
import { RunningApp } from "../driver/RunningApp.ts";
import { LookFor } from "../driver/Waits.ts";
import { WindowControls } from "../driver/WindowControls.ts";
import { BrowserPage } from "./BrowserPage.ts";
import { EndFailedStart } from "./EndFailedStart.ts";
import { HelperOrder } from "./HelperOrder.ts";
import { LogLostHelper } from "./LogLostHelper.ts";
import { PageAddress } from "./PageAddress.ts";

/** The number that Windows gives each key that is no letter or digit. */
const _virtualKeys: ReadonlyMap<string, number> = new Map([["Control", 0x11], ["Shift", 0x10], ["Alt", 0x12],
    ["Tab", 0x09], ["Enter", 0x0D], ["Escape", 0x1B], ["Home", 0x24], ["End", 0x23], ["Left", 0x25], ["Up", 0x26],
    ["Right", 0x27], ["Down", 0x28], ["Backspace", 0x08], ["F5", 0x74], [" ", 0x20], ["-", 0xBD], ["=", 0xBB],
    [";", 0xBA], ["/", 0xBF], ["\\", 0xDC], [".", 0xBE], [",", 0xBC]]);

/** The app on Windows, with a helper beside it and the protocol of the browser to its page. */
export class WindowsApp extends RunningApp {
    /** ISystem. */
    public readonly Modifier = "Control";

    /** ISystem. */
    public readonly HearsDragsLate = false;

    /** What works the dialogs and the window of the app without input. */
    public readonly Controls = new WindowControls((kind, rest) => this.Order(kind, rest), () => this.State);

    /** IDesktopSystem. */
    public readonly DragPause = 0;

    /** IDesktopSystem. */
    public readonly TitleBarShift = 0;

    /** IDesktopSystem. */
    public readonly MoveError = 0;

    /** The program of native/Windows/Helper.rs for this app. */
    private readonly _helper: ChildProcess;

    /** Fails once the helper ended. */
    private readonly _helperEnd: Promise<never>;

    /** What the app got at its start. */
    private readonly _given: IAppStart;

    /** The time of the start, in milliseconds since 1970. */
    private readonly _startTime: number;

    /** The page, once somebody asked for it. */
    private _page: Promise<BrowserPage> | null = null;

    /** Listens to the app and to its helper. */
    private constructor(app: ChildProcess, helper: ChildProcess, start: IAppStart, startTime: number) {
        super(app);
        this._helper = helper;
        this._given = start;
        this._startTime = startTime;
        helper.stdin?.on("error", LogLostHelper);
        const { promise, reject } = Promise.withResolvers<never>();
        this._helperEnd = promise;
        // Only an order that waits then has to fail.
        promise.catch(() => null);
        helper.once("exit", code => {
            reject(new Error(`the helper of the app ended with ${String(code)}`));
        });

        if (helper.stdout !== null) {
            createInterface(helper.stdout).on("line", line => {
                this.Take(line);
            });
        }
    }

    /** Starts the app, and returns once the helper tells of its windows. */
    public static async Start(program: string, helper: string, start: IAppStart): Promise<WindowsApp> {
        const startTime = Date.now();
        const { User: user, Variables: variables } = start;
        // Windows finds the folder for the data of the app by the folder of the user. Node.js puts a program that is
        // not detached into a job, in which Windows ends a program that crashes without a dump.
        const running = spawn(program, [], { detached: true, windowsHide: start.IsHidden,
            stdio: ["ignore", "pipe", "pipe"],
            env: { ...process.env, USERPROFILE: user.Home, LOCALAPPDATA: user.AllApps, ...variables } });
        const app = new WindowsApp(running, spawn(helper, [], { stdio: ["pipe", "pipe", "inherit"] }), start,
            startTime);

        try {
            await app.Order(HelperOrder.Watch, `${String(running.pid)}\n`);
            await app.Settle();
        } catch (error: unknown) {
            throw await EndFailedStart(app, start, error);
        }

        return app;
    }

    /** ISystem. */
    public async Evaluate(script: string): Promise<string> {
        return (await this.Page()).Evaluate(script, false);
    }

    /** IDesktopSystem. */
    public async EvaluateInApp(script: string): Promise<string> {
        return (await this.Page()).Evaluate(script, true);
    }

    /** Brings the window to the front, where Windows can leave another program at the start. */
    public async BringToFront(): Promise<void> {
        await this.Order(HelperOrder.BringToFront, "\n");
    }

    /**
     * What Windows finds at each point of the screen: the number that the window there gives to its part, and the kind,
     * the program and the place of that window.
     */
    public async PartsAt(points: readonly (readonly [number, number])[]):
    Promise<readonly Readonly<{ Part: number; Window: string }>[]> {
        const answer = await this.Order(HelperOrder.TellParts, `${points.map(point => point.join(",")).join(" ")}\n`);
        return answer.trimEnd().split("\n").map(line => {
            const [part, ...found] = line.split("\t");
            return { Part: Number(part), Window: found.join(" ") };
        });
    }

    /** RunningApp. */
    public async WindowsAbove(): Promise<string> {
        return (await this.Order(HelperOrder.ListAbove, "\n")).replaceAll("\t", " ");
    }

    /** The kind of the window at the point of the screen. */
    public KindAt(point: readonly [number, number]): Promise<string> {
        return this.Order(HelperOrder.TellKind, `${point.join(",")}\n`);
    }

    /** Sets the scale of the display, in steps from the one that Windows recommends. */
    public async SetDisplayScale(step: number): Promise<void> {
        await this.Order(HelperOrder.SetScale, `${String(step)}\n`);
    }

    /** Turns the contrast theme of Windows on or off. */
    public async SetContrast(isOn: boolean): Promise<void> {
        await this.Order(HelperOrder.SetContrast, `${String(Number(isOn))}\n`);
    }

    /** Opens the file that the pattern finds as soon as it exists, so that no program can rename or remove it. */
    public async HoldFile(pattern: string): Promise<void> {
        await this.Order(HelperOrder.HoldFile, `${pattern}\n`);
    }

    /** Closes that file. */
    public async LetGoOfFile(): Promise<void> {
        await this.Order(HelperOrder.ReleaseFile, "\n");
    }

    /** RunningApp. */
    public async Family(): Promise<readonly IProcess[]> {
        const answer = await this.Order(HelperOrder.ListProcesses, "\n");
        return answer.split(";").filter(entry => entry !== "").map(entry => {
            const [id, ...name] = entry.split(" ");
            return { Id: Number(id), Name: name.join(" ") };
        });
    }

    /** RunningApp. */
    public override async IsCrashing(): Promise<boolean> {
        return await this.Order(HelperOrder.TellCrash, "\n") === "1";
    }

    /** RunningApp. A message of Windows tells its text only through the interface for screen readers. */
    public MessageText(): Promise<string> {
        return LookFor("the text of the message", async () => {
            const text = await this.Order(HelperOrder.ReadMessage, "\n");
            return text === "" ? null : text;
        });
    }

    /** RunningApp. */
    public PictureCommand(file: string): ICommand {
        return { Program: this._helper.spawnfile, Arguments: [file] };
    }

    /** RunningApp. */
    public IsRunning(id: number): boolean {
        try {
            return process.kill(id, 0);
        } catch (error: unknown) {
            if (HasCode(error, "ESRCH")) {
                return false;
            }

            throw error;
        }
    }

    /** RunningApp. */
    public async Hold(id: number, isHeld: boolean): Promise<void> {
        await this.Order(isHeld ? HelperOrder.StopProcess : HelperOrder.ContinueProcess, `${String(id)}\n`);
    }

    /** RunningApp. */
    protected EndAll(): void {
        this._page?.then(page => {
            page.Close();
        }, () => null);
        this._helper.stdin?.end(`${HelperOrder.EndProcesses} 0\n`);
        // A helper that hangs or ended ends no app, and one that hangs keeps the test program alive.
        setTimeout(() => {
            this._helper.kill();

            if (!this.HasEnded) {
                spawn("taskkill", ["/F", "/T", "/PID", String(this.Process.pid)], { stdio: "ignore" });
            }
        }, this._helper.exitCode === null ? Limits.Step : 0).unref();
    }

    /** RunningApp. */
    protected override Order(kind: string, rest: string): Promise<string> {
        return Promise.race([super.Order(kind, rest), this._helperEnd]);
    }

    /** RunningApp. */
    protected OrderOf(step: InputStep): string {
        return OrderOfStep(step, key => _virtualKeys.get(key) ?? key.toUpperCase().charCodeAt(0));
    }

    /** RunningApp. */
    protected Send(text: string): void {
        this._helper.stdin?.write(text);
    }

    /** The page, once it answers. The first web view on a new machine has taken more than 20 seconds. */
    private Page(): Promise<BrowserPage> {
        this._page ??= LookFor("the page of the app", () => {
            if (this.HasEnded) {
                throw new Error(`The app ended before its page opened, and wrote ${this.Output}`);
            }

            return PageAddress(this._given.User, this._startTime);
        }, () => this.Output, 2 * Limits.Load).then(address => BrowserPage.Open(address, ReadPageScript()));
        return this._page;
    }
}