import { spawn } from "node:child_process";
import { readFileSync, rmSync } from "node:fs";
import { createServer, type Socket } from "node:net";
import { createInterface } from "node:readline";
import type { InputStep } from "../driver/InputStep.ts";
import { Limits } from "../driver/Limits.ts";
import { RunningApp } from "../driver/RunningApp.ts";
import { Within } from "../driver/Waits.ts";

/** What a start of the app on Linux takes. */
interface ILinuxStart {
    /** The program of the app. */
    readonly Program: string;

    /** The library of Probe.c. */
    readonly Probe: string;

    /** The file with the script of the probe. */
    readonly Script: string;

    /** The path of a socket that does not exist yet. */
    readonly Socket: string;

    /** The variables of the app, among them those of its screen. */
    readonly Environment: Readonly<NodeJS.ProcessEnv>;

    /** Whether the pointer goes through Mutter in place of the X server. */
    readonly IsUnderMutter: boolean;
}

/** The number that X11 gives each key that is no letter or sign. */
const _keysyms: ReadonlyMap<string, number> = new Map([["Control", 0xFFE3], ["Shift", 0xFFE1], ["Alt", 0xFFE9],
    ["Tab", 0xFF09], ["Enter", 0xFF0D], ["Escape", 0xFF1B], ["Home", 0xFF50], ["Left", 0xFF51], ["Up", 0xFF52],
    ["Right", 0xFF53], ["Down", 0xFF54], ["End", 0xFF57], ["Backspace", 0xFF08], ["F5", 0xFFC2]]);

/** The microseconds of a millisecond. */
const _microseconds = 1000;

/** The state of a process that ended and that nobody waited for yet. */
const _ended = ") Z ";

/** The file of the system about the process. */
function ProcessFile(id: number, name: string): string {
    return readFileSync(`/proc/${String(id)}/${name}`, "utf8");
}

/** What the reader gives for a process, or the other value when the process is gone. */
function ReadProcess<Result>(read: () => Result, gone: Result): Result {
    try {
        return read();
    } catch (error: unknown) {
        if (error instanceof Error && "code" in error && (error.code === "ENOENT" || error.code === "ESRCH")) {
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
export class LinuxApp extends RunningApp {
    /** ISystem. */
    public readonly Modifier = "Control";

    /** The connection to the probe, once it is there. */
    private _socket: Socket | null = null;

    /** Starts the app and waits until its probe answers. */
    public static async Start(start: ILinuxStart): Promise<LinuxApp> {
        const server = createServer();
        const { promise: connected, resolve } = Promise.withResolvers<Socket>();
        server.once("connection", resolve);
        await new Promise<void>(listening => {
            server.listen(start.Socket, listening);
        });
        const app = new LinuxApp(spawn(start.Program, [], { stdio: ["ignore", "pipe", "pipe"], env: {
            ...start.Environment,
            LD_PRELOAD: start.Probe,
            PROBE_POINTER: start.IsUnderMutter ? "mutter" : "xtest",
            PROBE_SCRIPT: start.Script,
            PROBE_SOCKET: start.Socket,
        } }));

        try {
            app.Attach(await Within(Limits.Load, "the probe in the app", Promise.race([connected, app.EndBefore()])));
        } catch (error: unknown) {
            app.Kill();
            throw error;
        } finally {
            server.close();
            rmSync(start.Socket, { force: true });
        }

        return app;
    }

    /** ISystem. */
    public Evaluate(script: string): Promise<string> {
        return this.Order("E", `${String(Buffer.byteLength(script))}\n${script}`);
    }

    /** Clicks the button of the label in the open message of the app, which the page has no part in. */
    public async ClickMessageButton(label: string): Promise<void> {
        await this.Order("B", `${label}\n`);
    }

    /** RunningApp. */
    public Family(): Promise<readonly Readonly<{ Id: number; Name: string }>[]> {
        return Promise.resolve(this.Process.pid === undefined ? [] : DescendantsOf(this.Process.pid));
    }

    /** RunningApp. */
    public IsRunning(id: number): boolean {
        return ReadProcess(() => !ProcessFile(id, "stat").includes(_ended), false);
    }

    /** RunningApp. */
    public Kill(): void {
        this.Process.kill("SIGKILL");
    }

    /** RunningApp. */
    protected OrderOf(step: InputStep): string {
        if ("Move" in step) {
            return `m${step.Move.join(",")}`;
        }

        if ("Down" in step) {
            return `d${String(step.Down)}`;
        }

        if ("Up" in step) {
            return `u${String(step.Up)}`;
        }

        if ("Pause" in step) {
            return `p${String(Math.round(step.Pause * _microseconds))}`;
        }

        const [letter, key] = "Press" in step ? ["k", step.Press] : ["K", step.Release];
        return `${letter}${String(_keysyms.get(key) ?? key.charCodeAt(0))}`;
    }

    /** RunningApp. */
    protected Send(text: string): void {
        this._socket?.write(text);
    }

    /** Talks to the probe through the socket from now on. */
    private Attach(socket: Socket): void {
        this._socket = socket;
        // The end of the app breaks the connection, which the open orders learn from the end itself.
        socket.on("error", error => {
            this.Output += `The connection to the probe ended: ${error.message}\n`;
        });
        createInterface(socket).on("line", line => {
            this.Take(line);
        });
    }

    /** Fails once the app ends. */
    private async EndBefore(): Promise<never> {
        const code = await this.Ended;
        throw new Error(`the app ended with the code ${String(code)} before its page opened, and wrote ${this.Output}`);
    }
}