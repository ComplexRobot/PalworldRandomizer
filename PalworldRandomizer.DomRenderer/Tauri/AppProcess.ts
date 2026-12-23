import type { TerminatedPayload } from "@tauri-apps/plugin-shell";
import { ErrorText } from "../Renderer/ErrorText.ts";
import type { IDotNetSetup } from "../UI/Host/IDotNetSetup.js";
import { LogError } from "./HostLog.ts";
import type { IAppProcess } from "./IAppProcess.js";
import type { IAppProgram } from "./IAppProgram.js";
import type { IDotNetSource } from "./IDotNetSource.js";
import { MissingDotNetError } from "./MissingDotNetError.ts";
import type { ProgramStart } from "./ProgramStart.js";

/** The app's .NET process, which ends with the host. */
export class AppProcess implements IAppProcess {
    /** Gives the folders to try for .NET. */
    private readonly _dotNet: IDotNetSource;

    /** Starts the program. */
    private readonly _start: ProgramStart;

    /** Settles with how the process ended, once it does. */
    private readonly _ended = Promise.withResolvers<TerminatedPayload>();

    /** Settles with the running program, and rejects when it did not start. Null before the start. */
    private _program: Promise<IAppProgram> | null = null;

    /** Settles once every error so far is written. */
    private _written: Promise<void> = Promise.resolve();

    /** Starts the program with the first .NET of the source that fits. */
    public constructor(dotNet: IDotNetSource, start: ProgramStart) {
        this._dotNet = dotNet;
        this._start = start;
    }

    /** The installation of the .NET that the process needs. */
    public get DotNet(): IDotNetSetup {
        return this._dotNet;
    }

    /** Settles with how the process ended. */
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
        return program.DotNetFolder !== null;
    }

    /**
     * Writes the text of an error of the page to the standard input of the process, after the errors before it, as a
     * line that holds a JSON string. Logs why the process got none.
     */
    public ReportError(text: string): void {
        this._written = this._written.then(async () => {
            const program = await this.Program();
            await program.WriteLine(JSON.stringify(text));
        }).catch((failure: unknown) => {
            LogError(ErrorText(failure));
        });
    }

    /** The running program, which starts now unless it started before. */
    private Program(): Promise<IAppProgram> {
        this._program ??= this.Launch();
        return this._program;
    }

    /** Starts the program with each folder until one has a .NET that fits. */
    private async Launch(): Promise<IAppProgram> {
        for await (const folder of this._dotNet.Candidates()) {
            try {
                const program = await this._start(folder);
                this._dotNet.Fits();
                this._ended.resolve(program.Ended);
                return program;
            } catch (error: unknown) {
                if (!(error instanceof MissingDotNetError)) {
                    throw error;
                }
            }
        }

        throw new MissingDotNetError();
    }
}