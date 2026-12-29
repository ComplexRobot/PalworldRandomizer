import { Child, Command, type TerminatedPayload } from "@tauri-apps/plugin-shell";
import { EndText } from "./AppEnd.ts";
import { DotNetSystem } from "./DotNetSystem.ts";
import type { IAppProgram } from "./IAppProgram.js";
import type { IDotNetCandidate } from "./IDotNetCandidate.js";
import { IsSystemError } from "./IsSystemError.ts";
import { LacksFittingDotNet } from "./LauncherExit.ts";
import { UnfitDotNetError } from "./UnfitDotNetError.ts";

/** The app's program, as the capability names it that the build writes for the file of the program. */
const _program = "AppProcess";

/** The key under which the page notes the id of the process, for the page that the window loads in its place. */
const _processKey = "AppProcess";

/** The environment variable that keeps the launcher of a .NET program on Windows from showing a message of its own. */
const _silentLauncher = "DOTNET_DISABLE_GUI_ERRORS";

/**
 * The environment variable in which the program gets the mark of the .NET that the app installed and on which it runs,
 * and the marks of what it removes: each .NET that the app no longer needs and each program of another version of the
 * app. The program does not run without it.
 */
const _installedDotNets = "PALWORLD_RANDOMIZER_DOTNET";

/** The first character of a line in which the program tells a state of a request, as JSON text. */
const _stateStart = "{";

/** The errors of the system for a pipe that nothing reads any more: 32 on Linux and macOS, 109 and 232 on Windows. */
const _closedPipe: readonly number[] = [32, 109, 232];

/**
 * The command that starts the program with the .NET. It gives the output as bytes, because .NET on Windows writes a
 * crash in the character set of the system, and the plugin drops each line of a text that is no UTF-8.
 */
function ProgramCommand({ Installed: installed, Unneeded: unneeded }: IDotNetCandidate): Command<Uint8Array> {
    const folder = installed === null ? {} : { [DotNetSystem().FolderVariable]: installed.Path };
    const marks = JSON.stringify({ Used: installed?.Mark ?? null, Unneeded: unneeded });
    return Command.create(_program, [], {
        encoding: "raw",
        env: { [_silentLauncher]: "1", [_installedDotNets]: marks, ...folder },
    });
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
 * Settles with null once the command wrote its first line, and hands take each line after that. The line with the lists
 * of a game comes in many parts, so only the new part is searched for the end of the line.
 */
function FirstLine(command: Command<Uint8Array>, take: (line: string) => void): Promise<null> {
    const decoder = new TextDecoder();
    let hasAnswered = false;
    let parts: readonly string[] = [];
    return new Promise(resolve => {
        command.stdout.on("data", bytes => {
            const [end = "", ...starts] = decoder.decode(new Uint8Array(bytes), { stream: true }).split("\n");
            parts = [...parts, end];
            const rest = starts.pop();

            if (rest !== undefined) {
                const lines = [parts.join(""), ...starts].map(line => line.replace(/\r$/, ""));
                parts = [rest];
                lines.slice(hasAnswered ? 0 : 1).forEach(take);
                hasAnswered = true;
                resolve(null);
            }
        });
    });
}

/** Writes the line to the process, unless the process has ended, which the plugin tells by itself. */
async function WriteLine(child: Child, line: string): Promise<void> {
    try {
        await child.write(`${line}\n`);
    } catch (error: unknown) {
        if (!IsSystemError(error, _closedPipe)) {
            throw error;
        }
    }
}

/** Gives what writes lines to the process, one after the other. A line that fails does not hold up the next one. */
function LineWriter(child: Child): (line: string) => Promise<void> {
    let last: Promise<void> = Promise.resolve();
    return line => {
        last = Promise.allSettled([last]).then(() => WriteLine(child, line));
        return last;
    };
}

/**
 * Starts the app's program, which ends with the host, with the .NET, or with one that its launcher finds in the places
 * that Microsoft documents. Settles once the program wrote its first line or ended. Throws an UnfitDotNetError when its
 * launcher cannot use that .NET. Hands logError the end of the process as one error, with what the process wrote to its
 * standard error, unless its launcher found no .NET in those places or none that it could load. Calls tellAnswer after
 * the first line. Hands takeState each later line with a state of a request, and logError each other one, which tells
 * why a .NET that the app no longer needs or a program of another version of the app stays, what the game files lack or
 * that an icon was not saved.
 */
export async function StartProgram(dotNet: IDotNetCandidate, logError: (error: unknown) => void,
    tellAnswer: () => void, takeState: (line: string) => void): Promise<IAppProgram> {
    const command = ProgramCommand(dotNet);
    const decoder = new TextDecoder();
    let written = "";
    command.stderr.on("data", bytes => {
        written += decoder.decode(new Uint8Array(bytes), { stream: true });
    });
    command.on("error", logError);
    const ended = new Promise<TerminatedPayload>(resolve => {
        command.on("close", end => {
            if (dotNet.Installed !== null || !LacksFittingDotNet(end)) {
                logError(EndText(end, written));
            }

            resolve(end);
        });
    });
    const answered = FirstLine(command, line => {
        if (line.startsWith(_stateStart)) {
            takeState(line);
        } else {
            logError(line);
        }
    });
    await EndEarlierProcess();
    const child = await command.spawn();
    sessionStorage.setItem(_processKey, String(child.pid));
    const end = await Promise.race([answered, ended]);

    if (end === null) {
        tellAnswer();
    } else if (LacksFittingDotNet(end)) {
        throw new UnfitDotNetError();
    }

    return {
        DotNet: dotNet,
        HasAnswered: end === null,
        Ended: ended,
        Write: LineWriter(child),
    };
}