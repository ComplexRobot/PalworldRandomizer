import type { ChildProcess } from "node:child_process";
import Path from "node:path";
import { ConnectedApp } from "../driver/ConnectedApp.ts";
import type { ICommand } from "../driver/ICommand.ts";
import type { IConnectedStart } from "../driver/IConnectedStart.ts";
import type { InputStep } from "../driver/InputStep.ts";
import type { IWindowState } from "../driver/IWindowState.ts";
import { Limits } from "../driver/Limits.ts";
import { OrderOfStep } from "../driver/OrderOfStep.ts";
import { ProbeOrder } from "../driver/ProbeOrder.ts";
import { ChordSteps, TypingSteps } from "../driver/TypedText.ts";
import { LookFor } from "../driver/Waits.ts";
import type { IMacWindowState } from "./IMacWindowState.ts";
import { MacKeyCode } from "./MacKeyCode.ts";
import { CountScript, LeaveScript } from "./PageRequests.ts";
import { ReadMacWindowState } from "./ReadMacWindowState.ts";
import { RunTool } from "./RunTool.ts";
import { ScreenCapture } from "./ScreenCapture.ts";

/** What a start of the app on macOS takes. */
interface IMacStart extends IConnectedStart {
    /** The folder that the app takes for that of the user. */
    readonly Home: string;

    /** Whether the app stays behind the windows of others and leaves them the keys. */
    readonly IsBehind: boolean;
}

/** A line of ps with the number of a process, that of its parent and its program. */
const _processLine = /^\s*(\d+)\s+(\d+)\s+(.*)$/;

/** The processes that the one of the number started, and those that they started, each with its program. */
function DescendantsOf(id: number): readonly Readonly<{ Id: number; Name: string }>[] {
    const { Output: output } = RunTool("ps", ["-axo", "pid=,ppid=,comm="]);
    const processes = output.split("\n").map(line => _processLine.exec(line) ?? [])
        .map(([, own, parent, name]) => ({ Id: Number(own), Parent: Number(parent), Name: name ?? "" }));

    /** The descendants of one process. */
    function Below(parent: number): readonly Readonly<{ Id: number; Name: string }>[] {
        return processes.filter(process => process.Parent === parent)
            .flatMap(process => [process, ...Below(process.Id)]);
    }

    return Below(id).filter(process => process.Name !== "ps");
}

/** The most milliseconds for the press of a button in a message. The program that does it tries for ten seconds. */
const _pressLimit = 20_000;

/** Whether the probe of macOS told the state. */
function IsMacState(state: IWindowState): state is IMacWindowState {
    return "IsFullScreen" in state;
}

/** The app on macOS, with the probe that DYLD_INSERT_LIBRARIES brings into it. */
export class MacApp extends ConnectedApp {
    /** ISystem. */
    public readonly Modifier = "Command";

    /** ISystem. */
    public readonly HearsDragsLate = true;

    /** IDesktopSystem. */
    public readonly MoveError = 0;

    /**
     * IDesktopSystem. A move that comes before macOS took the drag over leaves the window behind the pointer (#691),
     * and nothing tells when macOS has done so.
     */
    public readonly DragPause = 50;

    /** IDesktopSystem. */
    public readonly TitleBarShift = 6;

    /** The folder with the files of native_part.sh. */
    private readonly _tools: string;

    /** Listens to the process, and finds the native tools in the folder. */
    private constructor(process: ChildProcess, tools: string) {
        super(process);
        this._tools = tools;
    }

    /** Starts the app and waits until its probe answers. */
    public static Start(start: IMacStart): Promise<MacApp> {
        return this.Connect({ ...start, Environment: { ...start.Environment, HOME: start.Home,
            CFFIXED_USER_HOME: start.Home, DYLD_INSERT_LIBRARIES: start.Probe,
            ...start.IsBehind ? { PROBE_BEHIND: "1" } : {} } },
        process => new MacApp(process, Path.dirname(start.Probe)));
    }

    /** IDesktopSystem. */
    public override get State(): IMacWindowState {
        const state = super.State;

        if (!IsMacState(state)) {
            throw new Error("The probe of another system told the state.");
        }

        return state;
    }

    /** RunningApp. */
    protected override ReadState(value: unknown): IMacWindowState {
        return ReadMacWindowState(value);
    }

    /** The number of the process that runs the page. */
    public async PageProcess(): Promise<number> {
        return Number(await this.Order(ProbeOrder.TellPageProcess, "\n"));
    }

    /** RunningApp. */
    public override async WatchRequests(): Promise<void> {
        await this.EvaluateInApp(CountScript);
    }

    /** RunningApp. The app ends when it answers a request of a page that is gone (#860). */
    public override async EndRequests(): Promise<void> {
        await LookFor("the answer to each request of the page",
            async () => await this.EvaluateInApp(LeaveScript) === "true");
    }

    /** Brings the app to the front. */
    public async BringToFront(): Promise<void> {
        await this.Order(ProbeOrder.BringToFront, "\n");
    }

    /**
     * Presses the button in the message of the app with the text once it shows. A program of macOS shows the message,
     * and the main thread of the app waits for that, so the probe cannot help.
     */
    public async PressInMessage(text: string, button: string): Promise<void> {
        let errors = "";
        await LookFor(`the button ${button} in the message "${text}"`, () => {
            const [owner = ""] = RunTool("pgrep", ["-x", "UserNotificationCenter"]).Output.split("\n");

            if (owner === "") {
                return false;
            }

            const press = RunTool(Path.join(this._tools, "DragSource"), ["alerts", owner, text, button], _pressLimit);
            errors = press.Errors;
            return press.Output.includes("Pressed");
        }, () => `${errors}\n${this.Output}`, Limits.Load);
    }

    /** The kind of the control at the point of the screen, as the accessibility interface names it. */
    public KindAt(point: readonly [number, number]): Promise<string> {
        return this.Order(ProbeOrder.TellKind, `${point.join(",")}\n`);
    }

    /** Presses the keys that open the box for a path in the dialog. */
    public async OpenPathBox(): Promise<void> {
        await this.Input(ChordSteps(["Command", "Shift"], "g"));
    }

    /** Types the path into the box, and closes the box with Enter. */
    public async TypePath(path: string): Promise<void> {
        await this.Input([...TypingSteps(path), ...ChordSteps([], "Enter")]);
    }

    /** RunningApp. */
    public Family(): Promise<readonly Readonly<{ Id: number; Name: string }>[]> {
        return Promise.resolve(this.Process.pid === undefined ? [] : DescendantsOf(this.Process.pid));
    }

    /** RunningApp. The system starts the process of the page for the app. */
    public override async ProcessesOfSystem(): Promise<readonly Readonly<{ Id: number; Name: string }>[]> {
        return [{ Id: await this.PageProcess(), Name: "the process of the page" }];
    }

    /** RunningApp. */
    public WindowsAbove(): Promise<string> {
        return Promise.resolve(this.State.IsOnTop ? "" : "A window that the probe does not name covers the middle.\n");
    }

    /** RunningApp. */
    public PictureCommand(file: string): ICommand {
        return ScreenCapture(file);
    }

    /** RunningApp. */
    public IsRunning(id: number): boolean {
        return RunTool("ps", ["-p", String(id)]).Code === 0;
    }

    /** RunningApp. */
    protected OrderOf(step: InputStep): string {
        return OrderOfStep(step, MacKeyCode);
    }
}