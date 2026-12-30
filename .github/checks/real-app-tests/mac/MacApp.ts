import { spawnSync } from "node:child_process";
import { ConnectedApp } from "../driver/ConnectedApp.ts";
import type { IConnectedStart } from "../driver/IConnectedStart.ts";
import type { InputStep } from "../driver/InputStep.ts";
import type { IWindowState } from "../driver/IWindowState.ts";
import { OrderOfStep } from "../driver/OrderOfStep.ts";
import { ProbeOrder } from "../driver/ProbeOrder.ts";
import { ChordSteps, TypingSteps } from "../driver/TypedText.ts";
import { LookFor } from "../driver/Waits.ts";
import type { IMacWindowState } from "./IMacWindowState.ts";
import { MacKeyCode } from "./MacKeyCode.ts";
import { CountScript, LeaveScript } from "./PageRequests.ts";
import { ReadMacWindowState } from "./ReadMacWindowState.ts";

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
    const { stdout } = spawnSync("ps", ["-axo", "pid=,ppid=,comm="], { encoding: "utf8" });
    const processes = stdout.split("\n").map(line => _processLine.exec(line) ?? [])
        .map(([, own, parent, name]) => ({ Id: Number(own), Parent: Number(parent), Name: name ?? "" }));

    /** The descendants of one process. */
    function Below(parent: number): readonly Readonly<{ Id: number; Name: string }>[] {
        return processes.filter(process => process.Parent === parent)
            .flatMap(process => [process, ...Below(process.Id)]);
    }

    return Below(id).filter(process => process.Name !== "ps");
}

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

    /** Starts the app and waits until its probe answers. */
    public static Start(start: IMacStart): Promise<MacApp> {
        return this.Connect({ ...start, Environment: { ...start.Environment, HOME: start.Home,
            CFFIXED_USER_HOME: start.Home, DYLD_INSERT_LIBRARIES: start.Probe,
            ...start.IsBehind ? { PROBE_BEHIND: "1" } : {} } }, process => new MacApp(process));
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

    /** RunningApp. */
    public WindowsAbove(): Promise<string> {
        return Promise.resolve(this.State.IsOnTop ? "" : "A window that the probe does not name covers the middle.\n");
    }

    /** RunningApp. */
    public IsRunning(id: number): boolean {
        return spawnSync("ps", ["-p", String(id)]).status === 0;
    }

    /** RunningApp. */
    protected OrderOf(step: InputStep): string {
        return OrderOfStep(step, MacKeyCode);
    }
}