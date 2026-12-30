// Usage: node RunMac.ts <folder with the app> <folder with the files of native_part.sh and tools.sh>
// Runs the checks of the real app on macOS, and fails when one of them fails each time.
import { chmodSync, mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import Path from "node:path";
import { ReportPart } from "../test-report/ReportPart.ts";
import { DotNetChecks } from "./checks/DotNetChecks.ts";
import { FileChecks } from "./checks/FileChecks.ts";
import { SettingsChecks } from "./checks/SettingsChecks.ts";
import { StartChecks } from "./checks/StartChecks.ts";
import { WindowChecks } from "./checks/WindowChecks.ts";
import { CheckRunner } from "./driver/CheckRunner.ts";
import type { ICheck } from "./driver/ICheck.ts";
import { MacChecks } from "./mac/MacChecks.ts";
import { MacMachine } from "./mac/MacMachine.ts";

/**
 * The names of the checks of every system that macOS or its web view can fail alone, first those that share an app. The
 * other checks run on Windows and Linux.
 */
const _names = {
    OnSharedApp: [
        "A drag docks a tab and brings it back, also with the release right after the last move",
        "A file from another program goes into the box under the pointer at each size of the page, or nowhere",
        "Cut, copied and pasted text goes through the clipboard of the system",
        "The keys with which a browser reloads, prints and searches a page do nothing",
    ],
    OnOwnApp: [
        "The app opens one titled window in front and in the middle of the screen, and its page has the keys",
        "The next start has the settings of the user, also after the app was killed",
        "The app follows each change of the game files, says what is wrong and writes it into the error log",
        "The app installs .NET when the computer has none, and answers the user meanwhile",
        "An installed .NET serves a start without the internet, and the error log says that no update came",
    ],
} as const;

/** The most starts of the app for the checks, with some in place of those that a failure spoiled. */
const _startLimit = 13;

/** The checks of the names, each of which has to exist. */
function ChecksOf(names: readonly string[]): readonly ICheck[] {
    const checks = [...StartChecks, ...WindowChecks, ...FileChecks, ...SettingsChecks, ...DotNetChecks];
    return names.map(name => {
        const found = checks.find(check => check.Name === name);

        if (found === undefined) {
            throw new Error(`No check is called "${name}".`);
        }

        return found;
    });
}

/** Runs the checks of the app with the native tools. */
async function RunMac(folder = "", tools = ""): Promise<void> {
    const program = Path.resolve(folder, "PalworldRandomizer");
    // An artifact of GitHub loses the right to run.
    chmodSync(program, 0o755);
    const machine = new MacMachine({ Program: program, Tools: Path.resolve(tools),
        Sockets: mkdtempSync(Path.join(tmpdir(), "s-")) });

    try {
        const runner = new CheckRunner(machine, Path.resolve(tools, "files"));
        const results = await runner.Run([...ChecksOf(_names.OnSharedApp), ...MacChecks, ...ChecksOf(_names.OnOwnApp)]);
        ReportPart({ Part: "Real app on macOS", Checks: results, Starts: runner.StartCount, StartLimit: _startLimit,
            RepeatedInputs: runner.RepeatedInputs });
    } finally {
        machine.Close();
    }
}

await RunMac(...process.argv.slice(2));