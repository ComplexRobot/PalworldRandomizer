import { execFile } from "node:child_process";
import Path from "node:path";
import { promisify } from "node:util";
import { Limits } from "../driver/Limits.ts";

/** Sets the text size of Windows as a factor, with the script beside this file. */
export async function SetTextSize(factor: number): Promise<void> {
    await promisify(execFile)("powershell.exe", ["-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File",
        Path.join(import.meta.dirname, "TextSize.ps1"), String(factor)], { timeout: Limits.Load });
}