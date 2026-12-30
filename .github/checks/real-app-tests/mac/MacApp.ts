import { spawnSync } from "node:child_process";
import { ConnectedApp } from "../driver/ConnectedApp.ts";
import type { IConnectedStart } from "../driver/IConnectedStart.ts";
import type { InputStep } from "../driver/InputStep.ts";
import type { IWindowState } from "../driver/IWindowState.ts";
import { Limits } from "../driver/Limits.ts";
import { OrderOfStep } from "../driver/OrderOfStep.ts";
import { ChordSteps, TypingSteps } from "../driver/TypedText.ts";
import { LookFor, Within } from "../driver/Waits.ts";
import type { IMacWindowState } from "./IMacWindowState.ts";
import { MacKeyCode } from "./MacKeyCode.ts";
import { CountScript, LeaveScript } from "./PageRequests.ts";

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
    public readonly MoveError = 0;

    /** Starts the app and waits until its probe answers. */
    public static Start(start: IMacStart): Promise<MacApp> {
        return this.Connect({ ...start, Environment: { ...start.Environment, HOME: start.Home,
            CFFIXED_USER_HOME: start.Home, DYLD_INSERT_LIBRARIES: start.Probe,
            ...start.IsBehind ? { PROBE_BEHIND: "1" } : {} } }, process => new MacApp(process));
    }

    /** ISystem. */
    public override get State(): IMacWindowState {
        const state = super.State;

        if (!IsMacState(state)) {
            throw new Error("The probe of another system told the state.");
        }

        return state;
    }

    /** The number of the process that runs the page. */
    public async PageProcess(): Promise<number> {
        return Number(await this.Order("W", "\n"));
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
        await this.Order("F", "\n");
    }

    /** The kind of the control at the point of the screen, as the accessibility interface names it. */
    public KindAt(point: readonly [number, number]): Promise<string> {
        return this.Order("H", `${point.join(",")}\n`);
    }

    /** Presses the keys that open the box for a path in the dialog. */
    public async OpenPathBox(): Promise<void> {
        await this.Input(ChordSteps(["Command", "Shift"], "g"));
    }

    /** ISystem. The dialog of macOS takes a path only from the keys, in the box that has to be open. */
    public override async Select(path: string): Promise<void> {
        await this.Input([...TypingSteps(path), ...ChordSteps([], "Enter")]);
        await this.StateWith(`${path} in the dialog`, state => state.Dialogs[0]?.File === path);
    }

    /** RunningApp. */
    public Family(): Promise<readonly Readonly<{ Id: number; Name: string }>[]> {
        return Promise.resolve(this.Process.pid === undefined ? [] : DescendantsOf(this.Process.pid));
    }

    /** RunningApp. */
    public IsRunning(id: number): boolean {
        return spawnSync("ps", ["-p", String(id)]).status === 0;
    }

    /** RunningApp. */
    protected OrderOf(step: InputStep): string {
        return OrderOfStep(step, MacKeyCode);
    }

    /** Waits until the state passes the test. */
    private async StateWith(what: string, test: (state: IMacWindowState) => boolean): Promise<void> {
        const { promise, resolve } = Promise.withResolvers<null>();

        /** Looks at the state. */
        const look = (): void => {
            if (test(this.State)) {
                resolve(null);
            }
        };
        const stop = this.Follow(look);
        look();

        try {
            await Within(Limits.Step, `${what} in ${JSON.stringify(this.State)}`, promise);
        } finally {
            stop();
        }
    }
}