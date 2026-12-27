import type { TerminatedPayload } from "@tauri-apps/plugin-shell";
import type { IAppProcess } from "./IAppProcess.js";
import type { IAppProgram } from "./IAppProgram.js";
import type { IDotNetSource } from "./IDotNetSource.js";
import type { IProgramFile } from "./IProgramFile.js";
import type { IProgramStates } from "./IProgramStates.js";
import { ProgramEndError } from "./ProgramEndError.ts";
import type { ProgramStart } from "./ProgramStart.js";
import type { ProgramState } from "./ProgramState.js";
import { UnfitDotNetError } from "./UnfitDotNetError.ts";

/** The app's .NET process, which ends with the host. */
export class AppProcess implements IAppProcess, IProgramStates {
    /** Gives each .NET to try. */
    private readonly _dotNet: IDotNetSource;

    /** The file of the program. */
    private readonly _file: IProgramFile;

    /** Starts the program. */
    private readonly _start: ProgramStart;

    /** Takes each state of the program. */
    private readonly _watchers: ((state: ProgramState) => void)[] = [];

    /** Settles with how the process ended, once it does and does not start again. */
    private readonly _ended = Promise.withResolvers<TerminatedPayload>();

    /** Settles with the running program, and rejects when it did not start. Null before the start. */
    private _program: Promise<IAppProgram> | null = null;

    /** Takes what gives each .NET to try, the file of the program and what starts it with a .NET. */
    public constructor(dotNet: IDotNetSource, file: IProgramFile, start: ProgramStart) {
        this._dotNet = dotNet;
        this._file = file;
        this._start = start;
    }

    /**
     * Settles with how the process ended. A process that ended on a damaged .NET of the app does not count, because the
     * app starts it again with another one. Rejects when that start fails.
     */
    public get Ended(): Promise<TerminatedPayload> {
        return this._ended.promise;
    }

    /** Hands the callback each state of the program from now on. */
    public Watch(changed: (state: ProgramState) => void): void {
        this._watchers.push(changed);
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
     * Writes the file of the program when it is missing and starts the program. Removes the file when that fails, since
     * it may be the cause, and the next start of the app writes it again.
     */
    private async Launch(): Promise<IAppProgram> {
        this.Tell("Waiting");

        try {
            return await this.StartOnAny(await this._file.Provide());
        } catch (error: unknown) {
            this._dotNet.Fails();
            this.Tell("Stopped");
            await this._file.Remove();
            throw error;
        }
    }

    /**
     * Starts the program with each .NET until one fits, and has it remove the other files. A program that ends before
     * its first line on a whole .NET fails by its own fault, so that no other .NET is tried.
     */
    private async StartOnAny(otherFiles: readonly string[]): Promise<IAppProgram> {
        for await (const dotNet of this._dotNet.Candidates()) {
            try {
                const program = await this._start({ ...dotNet, Unneeded: [...dotNet.Unneeded, ...otherFiles] });

                if (program.HasAnswered) {
                    this._dotNet.Fits();
                    this.Tell(program);
                    this.AwaitEnd(program).catch(this._ended.reject);
                    return program;
                }

                if (!await this._dotNet.IsDamaged(dotNet)) {
                    throw new ProgramEndError(await program.Ended);
                }
            } catch (error: unknown) {
                if (!(error instanceof UnfitDotNetError)) {
                    throw error;
                }
            }
        }

        throw new UnfitDotNetError();
    }

    /** Waits until the program ends. Starts it again when its .NET turns out to be damaged, else notes the end. */
    private async AwaitEnd(program: IAppProgram): Promise<void> {
        const end = await program.Ended;
        this.Tell("Stopped");

        if (await this._dotNet.IsDamaged(program.DotNet)) {
            this._program = this.Launch();
            await this._program;
        } else {
            this._dotNet.Fails();
            this._ended.resolve(end);
        }
    }

    /** Tells the state of the program. */
    private Tell(state: ProgramState): void {
        this._watchers.forEach(changed => {
            changed(state);
        });
    }
}