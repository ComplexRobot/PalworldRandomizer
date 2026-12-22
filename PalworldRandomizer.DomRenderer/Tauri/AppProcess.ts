import { type Child, Command, type TerminatedPayload } from "@tauri-apps/plugin-shell";
import { ErrorText } from "../Renderer/ErrorText.ts";
import { LogError } from "./HostLog.ts";
import type { IAppProcess } from "./IAppProcess.js";

/** The app's program, as tauri.conf.json and the capability of the page name it. */
const _program = "gen/PalworldRandomizer.AppProcess";

/** The environment variable that keeps the launcher of a .NET program on Windows from showing a message of its own. */
const _silentLauncher = "DOTNET_DISABLE_GUI_ERRORS";

/** The command that starts the app's program. */
export function AppCommand(): Command<string> {
    return Command.sidecar(_program, [], { env: { [_silentLauncher]: "1" } });
}

/** The app's .NET process, which starts with this object and ends with the host. */
export class AppProcess implements IAppProcess {
    /** Settles with the started process, and rejects when it did not start. */
    private readonly _child: Promise<Child>;

    /** Settles once every error so far is written. */
    private _written: Promise<void> = Promise.resolve();

    /** Settles with how the process ended. */
    public readonly Ended: Promise<TerminatedPayload>;

    /** Starts the process with the command. Logs what it writes to its standard error. */
    public constructor(command: Command<string>) {
        command.stderr.on("data", line => {
            LogError(line.trimEnd());
        });
        command.on("error", LogError);
        this.Ended = new Promise(resolve => {
            command.on("close", resolve);
        });
        this._child = command.spawn();
    }

    /** Settles once the process started, and rejects when it did not start. */
    public async Started(): Promise<void> {
        await this._child;
    }

    /**
     * Writes the text of an error of the page to the standard input of the process, after the errors before it, as a
     * line that holds a JSON string. Logs why the process got none.
     */
    public ReportError(text: string): void {
        this._written = this._written.then(async () => {
            const child = await this._child;
            await child.write(`${JSON.stringify(text)}\n`);
        }).catch((failure: unknown) => {
            LogError(ErrorText(failure));
        });
    }
}