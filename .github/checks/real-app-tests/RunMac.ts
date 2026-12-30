// Usage: node RunMac.ts <folder with the app> <folder that tools.sh got ready>
// Runs the checks of the real app on macOS, and fails when one of them fails each time.
import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import Path from "node:path";
import { DotNetChecks } from "./checks/DotNetChecks.ts";
import { FileChecks } from "./checks/FileChecks.ts";
import { RecoveryChecks } from "./checks/RecoveryChecks.ts";
import { SettingsChecks } from "./checks/SettingsChecks.ts";
import { StartChecks } from "./checks/StartChecks.ts";
import { WindowChecks } from "./checks/WindowChecks.ts";
import type { ICheck } from "./driver/ICheck.ts";
import { RunPart } from "./driver/RunPart.ts";
import { MacChecks } from "./mac/MacChecks.ts";
import { MacMachine } from "./mac/MacMachine.ts";

/** The checks of what macOS or its web view can fail alone. The other ones run on Windows and Linux. */
const _checks: readonly ICheck[] = [...[...StartChecks, ...WindowChecks, ...FileChecks].filter(check =>
    check.IsForMac), ...MacChecks, ...[...SettingsChecks, ...RecoveryChecks, ...DotNetChecks].filter(
    check => check.IsForMac)];

/** Runs the checks of the app with the native tools. */
async function RunMac(folder = "", tools = ""): Promise<void> {
    const sockets = mkdtempSync(Path.join(tmpdir(), "s-"));
    const paths = { Program: Path.resolve(folder, "PalworldRandomizer"), Tools: Path.resolve(tools), Sockets: sockets };
    await RunPart("Real app on macOS", () => Promise.resolve(new MacMachine(paths)), tools, _checks);
}

await RunMac(...process.argv.slice(2));