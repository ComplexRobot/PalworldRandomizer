import { type ChildProcess, spawn } from "node:child_process";
import { rmSync } from "node:fs";
import { createServer, type Socket } from "node:net";
import { createInterface } from "node:readline";
import type { IConnectedStart } from "./IConnectedStart.ts";
import { Limits } from "./Limits.ts";
import { RunningApp } from "./RunningApp.ts";
import { Within } from "./Waits.ts";

/** An app with a probe inside its process, which connects itself to a socket of the driver. */
export abstract class ConnectedApp extends RunningApp {
    /** The connection to the probe, once it is there. */
    private _socket: Socket | null = null;

    /** ISystem. */
    public Evaluate(script: string): Promise<string> {
        return this.Order("E", `${String(Buffer.byteLength(script))}\n${script}`);
    }

    /** RunningApp. */
    public MessageText(): Promise<string> {
        return Promise.resolve(this.State.Dialogs[0]?.Text ?? "");
    }

    /** RunningApp. */
    public Hold(id: number, isHeld: boolean): Promise<void> {
        process.kill(id, isHeld ? "SIGSTOP" : "SIGCONT");
        return Promise.resolve();
    }

    /** ISystem. */
    public EvaluateInApp(script: string): Promise<string> {
        return this.Order("A", `${String(Buffer.byteLength(script))}\n${script}`);
    }

    /** RunningApp. */
    protected EndAll(): void {
        const { pid: id } = this.Process;

        if (id === undefined) {
            return;
        }

        try {
            // The app leads a group of its own, in which its processes stay when it ends before them.
            process.kill(-id, "SIGKILL");
        } catch (error: unknown) {
            // macOS refuses the signal to a group whose last process ended and is not gone yet.
            if (!(error instanceof Error && "code" in error && (error.code === "ESRCH" || error.code === "EPERM"))) {
                throw error;
            }
        }
    }

    /** RunningApp. */
    protected Send(text: string): void {
        this._socket?.write(text);
    }

    /** Starts the app that the function makes of its process, and waits until its probe is connected. */
    protected static async Connect<Connected extends ConnectedApp>(start: IConnectedStart,
        make: (process: ChildProcess) => Connected): Promise<Connected> {
        const server = createServer();
        const { promise: connected, resolve } = Promise.withResolvers<Socket>();
        server.once("connection", resolve);
        await new Promise<void>(listening => {
            server.listen(start.Socket, listening);
        });
        const app = make(spawn(start.Program, [], { detached: true, stdio: ["ignore", "pipe", "pipe"], env: {
            ...start.Environment, PROBE_SCRIPT: start.Script, PROBE_SOCKET: start.Socket } }));

        try {
            app.Attach(await Within(Limits.Load, "the page or a message of the app",
                Promise.race([connected, app.EndBefore()])));
        } catch (error: unknown) {
            app.Kill();
            throw error;
        } finally {
            server.close();
            rmSync(start.Socket, { force: true });
        }

        return app;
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