import { Child, Command, type TerminatedPayload } from "@tauri-apps/plugin-shell";
import { EndText } from "./AppEnd.ts";
import { DotNetSystem } from "./DotNetSystem.ts";
import type { IAppProgram } from "./IAppProgram.js";
import type { IDotNetCandidate } from "./IDotNetCandidate.js";
import { LacksFittingDotNet } from "./LauncherExit.ts";
import { UnfitDotNetError } from "./UnfitDotNetError.ts";

/** The app's program, as tauri.conf.json and the capability of the page name it. */
const _program = "gen/PalworldRandomizer.AppProcess";

/** The key under which the page notes the id of the process, for the page that the window loads in its place. */
const _processKey = "AppProcess";

/** The environment variable that keeps the launcher of a .NET program on Windows from showing a message of its own. */
const _silentLauncher = "DOTNET_DISABLE_GUI_ERRORS";

/**
 * The environment variable in which the program gets the marks of each .NET that the app installed: of the one on which
 * it runs, and of those that it removes. The program does not run without it.
 */
const _installedDotNets = "PALWORLD_RANDOMIZER_DOTNET";

/**
 * The command that starts the program with the .NET. It gives the output as bytes, because .NET on Windows writes a
 * crash in the character set of the system, and the plugin drops each line of a text that is no UTF-8.
 */
function ProgramCommand({ Installed: installed, Unneeded: unneeded }: IDotNetCandidate): Command<Uint8Array> {
    const folder = installed === null ? {} : { [DotNetSystem().FolderVariable]: installed.Path };
    const marks = JSON.stringify({ Used: installed?.Mark ?? null, Unneeded: unneeded });
    return Command.sidecar(_program, [], {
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
 * Starts the app's program, which ends with the host, with the .NET, or with one that its launcher finds in the places
 * that Microsoft documents. Settles once the program wrote its first line or ended. Throws an UnfitDotNetError when its
 * launcher cannot use that .NET. Hands logError any other end of the process as one error, with what the process wrote
 * to its standard error, and calls tellAnswer after the first line.
 */
export async function StartProgram(dotNet: IDotNetCandidate, logError: (error: unknown) => void,
    tellAnswer: () => void): Promise<IAppProgram> {
    const command = ProgramCommand(dotNet);
    const decoder = new TextDecoder();
    let written = "";
    command.stderr.on("data", bytes => {
        written += decoder.decode(new Uint8Array(bytes), { stream: true });
    });
    command.on("error", logError);
    const ended = new Promise<TerminatedPayload>(resolve => {
        command.on("close", end => {
            if (!LacksFittingDotNet(end)) {
                logError(EndText(end, written));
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
        tellAnswer();
    } else if (LacksFittingDotNet(end)) {
        throw new UnfitDotNetError();
    }

    return {
        DotNet: dotNet,
        HasAnswered: end === null,
        Ended: ended,
    };
}