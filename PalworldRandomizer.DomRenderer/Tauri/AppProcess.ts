import { type Child, Command, type TerminatedPayload } from "@tauri-apps/plugin-shell";
import { ErrorText } from "../Renderer/ErrorText.ts";
import { FrameLine, type PageFrameKind } from "./AppFrame.ts";
import type { IAppProcess } from "./DesktopHost.ts";
import { LogError } from "./HostLog.ts";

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
    /** The lines that the process wrote before the page took them. */
    private readonly _early: string[] = [];

    /** Settles with the started process, and rejects when it did not start. */
    private readonly _child: Promise<Child>;

    /** Takes each line that the process writes, or null until the page takes them. */
    private _take: ((line: string) => void) | null = null;

    /** Settles once every frame so far is written. */
    private _written: Promise<void> = Promise.resolve();

    /** Settles with how the process ended. */
    public readonly Ended: Promise<TerminatedPayload>;

    /** Starts the process with the command. Logs what it writes to its standard error. */
    public constructor(command: Command<string>) {
        command.stdout.on("data", line => {
            this.Receive(line);
        });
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

    /** Hands take the lines that the process wrote so far, and from then on each new one. */
    public TakeLines(take: (line: string) => void): void {
        this._take = take;
        this._early.splice(0).forEach(take);
    }

    /** Sends the process the frame of the kind with the text, after the frames before it. Logs why it got none. */
    public Send(kind: PageFrameKind, text: string): void {
        this._written = this._written.then(async () => {
            const child = await this._child;
            await child.write(FrameLine(kind, text));
        }).catch((failure: unknown) => {
            LogError(ErrorText(failure));
        });
    }

    /** Hands on the line that the process wrote, or keeps it until the page takes the lines. */
    private Receive(line: string): void {
        if (this._take === null) {
            this._early.push(line);
            return;
        }

        this._take(line);
    }
}