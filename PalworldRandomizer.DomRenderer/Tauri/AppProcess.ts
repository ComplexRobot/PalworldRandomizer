import type { TerminatedPayload } from "@tauri-apps/plugin-shell";
import type { IDotNetSetup } from "../UI/Host/IDotNetSetup.js";
import type { IAppProcess } from "./IAppProcess.js";
import type { IAppProgram } from "./IAppProgram.js";
import type { IDotNetSource } from "./IDotNetSource.js";
import type { ProgramStart } from "./ProgramStart.js";
import { UnfitDotNetError } from "./UnfitDotNetError.ts";

/** The app's .NET process, which ends with the host. */
export class AppProcess implements IAppProcess {
    /** Gives each .NET to try. */
    private readonly _dotNet: IDotNetSource;

    /** Starts the program. */
    private readonly _start: ProgramStart;

    /** Settles with how the process ended, once it does and does not start again. */
    private readonly _ended = Promise.withResolvers<TerminatedPayload>();

    /** Settles with the running program, and rejects when it did not start. Null before the start. */
    private _program: Promise<IAppProgram> | null = null;

    /** Starts the program with the first .NET of the source that fits. */
    public constructor(dotNet: IDotNetSource, start: ProgramStart) {
        this._dotNet = dotNet;
        this._start = start;
    }

    /** The installation of the .NET that the process needs. */
    public get DotNet(): IDotNetSetup {
        return this._dotNet;
    }

    /**
     * Settles with how the process ended. A process that ended on a damaged .NET of the app does not count, because the
     * app starts it again with another one. Rejects when that start fails.
     */
    public get Ended(): Promise<TerminatedPayload> {
        return this._ended.promise;
    }

    /**
     * Starts the process unless it started before. Settles once it runs, which can take until .NET is installed, and
     * rejects when it did not start.
     */
    public async Start(): Promise<void> {
        await this.Program();
    }

    /**
     * Settles once the process runs with whether it runs on a .NET that the app installed. Starts it when needed, and
     * rejects when it did not start.
     */
    public async RunsOnOwnDotNet(): Promise<boolean> {
        const program = await this.Program();
        return program.DotNet.Installed !== null;
    }

    /** The running program, which starts now unless it started before. */
    private Program(): Promise<IAppProgram> {
        this._program ??= this.Launch();
        return this._program;
    }

    /**
     * Starts the program with each .NET until one fits. A program that ends before its first line on a whole .NET fails
     * by its own fault, so that no other .NET is tried.
     */
    private async Launch(): Promise<IAppProgram> {
        for await (const dotNet of this._dotNet.Candidates()) {
            try {
                const program = await this._start(dotNet);

                if (program.HasAnswered || !await this._dotNet.IsDamaged(dotNet)) {
                    this._dotNet.Fits();
                    this.AwaitEnd(program).catch(this._ended.reject);
                    return program;
                }
            } catch (error: unknown) {
                if (!(error instanceof UnfitDotNetError)) {
                    throw error;
                }
            }
        }

        throw new UnfitDotNetError();
    }

    /** Waits until the program ends. Starts it again when it had answered and its .NET turns out to be damaged. */
    private async AwaitEnd(program: IAppProgram): Promise<void> {
        const end = await program.Ended;

        if (program.HasAnswered && await this._dotNet.IsDamaged(program.DotNet)) {
            this._program = this.Launch();
            await this._program;
        } else {
            this._ended.resolve(end);
        }
    }
}