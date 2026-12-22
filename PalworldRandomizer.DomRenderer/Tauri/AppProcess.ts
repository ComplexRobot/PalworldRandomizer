import { error, warn } from "@tauri-apps/plugin-log";
import { type Child, Command, type TerminatedPayload } from "@tauri-apps/plugin-shell";
import { ErrorText } from "../Renderer/ErrorText.ts";
import { FrameLine, type PageFrameKind } from "./AppFrame.ts";

/** The app's program, as tauri.conf.json and the capability of the page name it. */
const _program = "gen/PalworldRandomizer.AppProcess";

/** The environment variable that keeps the launcher of a .NET program on Windows from showing a message of its own. */
const _silentLauncher = "DOTNET_DISABLE_GUI_ERRORS";

/**
 * The app's .NET process, which starts with this object. It has one frame a line on its standard input and output, and
 * ends with the host.
 */
export class AppProcess {
    /** The command that starts the program. */
    private readonly _command = Command.sidecar(_program, [], { env: { [_silentLauncher]: "1" } });

    /** The lines that the process wrote before the page took them. */
    private readonly _early: string[] = [];

    /** Takes each line that the process writes. */
    private _take: (line: string) => void = line => {
        this._early.push(line);
    };

    /** Settles with the started process, and rejects when it did not start. */
    private readonly _child: Promise<Child>;

    /** Settles once every frame so far is written. */
    private _written: Promise<void> = Promise.resolve();

    /** Settles with how the process ended. */
    public readonly Ended: Promise<TerminatedPayload>;

    /** Starts the process. Writes what it writes to its standard error to the standard output of the host. */
    public constructor() {
        this._command.stdout.on("data", line => {
            this._take(line);
        });
        this._command.stderr.on("data", line => {
            void warn(line.trimEnd());
        });
        this._command.on("error", text => {
            void error(text);
        });
        this.Ended = new Promise(resolve => {
            this._command.on("close", resolve);
        });
        this._child = this._command.spawn();
    }

    /** Settles once the process started, and rejects when it did not start. */
    public async Started(): Promise<void> {
        await this._child;
    }

    /** Hands take the lines that the process wrote so far, and from then on each new one. */
    public TakeLines(take: (line: string) => void): void {
        this._take = take;
        this._early.splice(0).forEach(take);
    }

    /** Sends the process the frame of the kind with the text, after the frames before it. */
    public Send(kind: PageFrameKind, text: string): void {
        this._written = this._written.then(async () => {
            const child = await this._child;
            await child.write(FrameLine(kind, text));
        }).catch((refused: unknown) => warn(ErrorText(refused)));
    }
}