import { Child, Command, type TerminatedPayload } from "@tauri-apps/plugin-shell";
import { EndText } from "./AppEnd.ts";
import { DotNetSystem } from "./DotNetSystem.ts";
import { LogError, LogPhase } from "./HostLog.ts";
import type { IAppProgram } from "./IAppProgram.js";
import { MissingDotNetError } from "./MissingDotNetError.ts";

/** The app's program, as tauri.conf.json and the capability of the page name it. */
const _program = "gen/PalworldRandomizer.AppProcess";

/** The key under which the page notes the id of the process, for the page that the window loads in its place. */
const _processKey = "AppProcess";

/** The environment variable that keeps the launcher of a .NET program on Windows from showing a message of its own. */
const _silentLauncher = "DOTNET_DISABLE_GUI_ERRORS";

/**
 * The last byte of the exit codes 0x80008083 and 0x80008096, with which the launcher of a .NET program ends on a system
 * without .NET and on one without the version that the program needs. Linux and macOS keep that byte alone.
 */
const _missingDotNetCodes: readonly number[] = [0x83, 0x96];

/** The bits of the last byte of an exit code. */
const _lastByte = 0xFF;

/** Whether the process ended because its launcher found no .NET for it. */
function LacksDotNet(end: TerminatedPayload): boolean {
    return end.code !== null && _missingDotNetCodes.includes(end.code & _lastByte);
}

/**
 * The command that starts the program with the .NET in the folder, or with one that the launcher finds for null. It
 * gives the output as bytes, because .NET on Windows writes a crash in the character set of the system, and the plugin
 * drops each line of a text that is no UTF-8.
 */
function ProgramCommand(dotNetFolder: string | null): Command<Uint8Array> {
    const folder = dotNetFolder === null ? {} : { [DotNetSystem().FolderVariable]: dotNetFolder };
    return Command.sidecar(_program, [], { encoding: "raw", env: { [_silentLauncher]: "1", ...folder } });
}

/**
 * Ends the process that a page before this one started. The host keeps that one when it loads the page again, and does
 * nothing for the id of a process that already ended.
 */
async function EndEarlierProcess(): Promise<void> {
    const id = sessionStorage.getItem(_processKey);

    if (id !== null) {
        await new Child(Number(id)).kill();
    }
}

/**
 * Starts the app's program, which ends with the host, with the .NET in the folder, or for null with one that its
 * launcher finds in the places that Microsoft documents. Settles once the program wrote its first line or ended. Throws
 * a MissingDotNetError when its launcher found no fitting .NET. Logs any other end of the process as one error, with
 * what the process wrote to its standard error.
 */
export async function StartProgram(dotNetFolder: string | null): Promise<IAppProgram> {
    const command = ProgramCommand(dotNetFolder);
    const decoder = new TextDecoder();
    let written = "";
    command.stderr.on("data", bytes => {
        written += decoder.decode(new Uint8Array(bytes), { stream: true });
    });
    command.on("error", LogError);
    const ended = new Promise<TerminatedPayload>(resolve => {
        command.on("close", end => {
            if (!LacksDotNet(end)) {
                LogError(EndText(end, written));
            }

            resolve(end);
        });
    });
    const answered = new Promise<null>(resolve => {
        command.stdout.once("data", () => {
            resolve(null);
        });
    });
    await EndEarlierProcess();
    const child = await command.spawn();
    sessionStorage.setItem(_processKey, String(child.pid));
    const end = await Promise.race([answered, ended]);

    if (end === null) {
        LogPhase("AppAnswered");
    } else if (LacksDotNet(end)) {
        throw new MissingDotNetError();
    }

    return {
        DotNetFolder: dotNetFolder,
        Ended: ended,
    };
}