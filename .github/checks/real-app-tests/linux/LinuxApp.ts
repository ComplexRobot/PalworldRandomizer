import { type ChildProcess, execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import Path from "node:path";
import { ConnectedApp } from "../driver/ConnectedApp.ts";
import { HasCode } from "../driver/HasCode.ts";
import type { ICommand } from "../driver/ICommand.ts";
import type { IConnectedStart } from "../driver/IConnectedStart.ts";
import type { InputStep } from "../driver/InputStep.ts";
import { Limits } from "../driver/Limits.ts";
import { OrderOfStep } from "../driver/OrderOfStep.ts";
import { LookFor } from "../driver/Waits.ts";
import { WindowControls } from "../driver/WindowControls.ts";

/** What a start of the app on Linux takes. */
interface ILinuxStart extends IConnectedStart {
    /** Whether the pointer goes through Mutter in place of the X server. */
    readonly IsUnderMutter: boolean;
}

/** The number that X11 gives each key that is no letter or sign. */
const _keysyms: ReadonlyMap<string, number> = new Map([["Control", 0xFFE3], ["Shift", 0xFFE1], ["Alt", 0xFFE9],
    ["Tab", 0xFF09], ["Enter", 0xFF0D], ["Escape", 0xFF1B], ["Home", 0xFF50], ["Left", 0xFF51], ["Up", 0xFF52],
    ["Right", 0xFF53], ["Down", 0xFF54], ["End", 0xFF57], ["Backspace", 0xFF08], ["F5", 0xFFC2]]);

/** The state of a process that ended and that nobody waited for yet. */
const _ended = ") Z ";

/** What the system tells of a process whose memory it writes down after a crash. */
const _crashing = /^CoreDumping:\s*1$/mu;

/** The file of the system about the process. */
function ProcessFile(id: number, name: string): string {
    return readFileSync(`/proc/${String(id)}/${name}`, "utf8");
}

/** What the reader gives for a process, or the other value when the process is gone. */
function ReadProcess<Result>(read: () => Result, gone: Result): Result {
    try {
        return read();
    } catch (error: unknown) {
        if (HasCode(error, "ENOENT", "ESRCH")) {
            return gone;
        }

        throw error;
    }
}

/** The processes that the one of the number started, and those that they started, each with its program. */
function DescendantsOf(id: number): readonly Readonly<{ Id: number; Name: string }>[] {
    const children = ReadProcess(() => ProcessFile(id, `task/${String(id)}/children`), "").trim();
    return children.split(" ").filter(child => child !== "").map(Number).flatMap(child => [
        { Id: child, Name: ReadProcess(() => ProcessFile(child, "cmdline"), "").split("\0")[0] ?? "" },
        ...DescendantsOf(child),
    ]);
}

/** The app on Linux, with the probe that LD_PRELOAD brings into it. */
export class LinuxApp extends ConnectedApp {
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
    public readonly MoveError: number;

    /** The variables with the screen of the app. */
    private readonly _environment: Readonly<NodeJS.ProcessEnv>;

    /**
     * Drives the app. Mutter multiplies the width of a moved window by the part of it left of the press, and drops the
     * fraction of the result.
     */
    private constructor(app: ChildProcess, { Environment: environment, IsUnderMutter: isUnderMutter }: ILinuxStart) {
        super(app);
        this._environment = environment;
        this.MoveError = isUnderMutter ? 1 : 0;
    }

    /** Starts the app and waits until its probe answers. */
    public static Start(start: ILinuxStart): Promise<LinuxApp> {
        return this.Connect({ ...start, Environment: { ...start.Environment, LD_PRELOAD: start.Probe,
            PROBE_POINTER: start.IsUnderMutter ? "mutter" : "xtest" } }, app =>
            new LinuxApp(app, start));
    }

    /** RunningApp. */
    public Family(): Promise<readonly Readonly<{ Id: number; Name: string }>[]> {
        return Promise.resolve(this.Process.pid === undefined ? [] : DescendantsOf(this.Process.pid));
    }

    /**
     * Has the window manager keep as many rows at the bottom of the screen free as a panel of the desktop does, as long
     * as this app runs, which has to have the only window. Gives the height that is left.
     */
    public async KeepBottomFree(rows: number): Promise<number> {
        const [window = ""] = /0x[\da-f]+/u.exec(this.ReadProperty("-root", "_NET_CLIENT_LIST")) ?? [];
        const before = this.FreeHeight;
        this.ReadProperty("-id", window, "-format", "_NET_WM_STRUT", "32c", "-set", "_NET_WM_STRUT",
            `0, 0, 0, ${String(rows)}`);
        await LookFor("a smaller free area", () => this.FreeHeight === before - rows,
            () => this.ReadProperty("-root", "_NET_WORKAREA"));
        return before - rows;
    }

    /** RunningApp. The checks start each window on their own screens, and no other program opens one there. */
    public WindowsAbove(): Promise<string> {
        return Promise.resolve("");
    }

    /** RunningApp. */
    public PictureCommand(file: string): ICommand {
        return { Program: "/usr/bin/python3", Environment: this._environment,
            Arguments: ["-B", Path.join(import.meta.dirname, "save_picture.py"), file] };
    }

    /** RunningApp. */
    public override IsCrashing(): Promise<boolean> {
        const { pid: id } = this.Process;
        return Promise.resolve(id !== undefined && ReadProcess(() => _crashing.test(ProcessFile(id, "status")), false));
    }

    /** RunningApp. */
    public IsRunning(id: number): boolean {
        return ReadProcess(() => !ProcessFile(id, "stat").includes(_ended), false);
    }

    /** RunningApp. */
    protected OrderOf(step: InputStep): string {
        return OrderOfStep(step, key => _keysyms.get(key) ?? key.charCodeAt(0));
    }

    /** The height of the screen that the panels leave free. */
    private get FreeHeight(): number {
        return Number(/_NET_WORKAREA\(CARDINAL\) = \d+, \d+, \d+, (\d+)/u.exec(
            this.ReadProperty("-root", "_NET_WORKAREA"))?.[1]);
    }

    /** Runs xprop, which reads or writes a property of a window. */
    private ReadProperty(...order: readonly string[]): string {
        return execFileSync("xprop", order, { env: this._environment, encoding: "utf8", timeout: Limits.Step });
    }
}