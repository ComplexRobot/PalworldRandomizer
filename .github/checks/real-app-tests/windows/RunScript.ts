import { execFile } from "node:child_process";
import Path from "node:path";
import { Limits } from "../driver/Limits.ts";

/** Runs the script of PowerShell in this folder with the value, and gives what it wrote. */
export function RunScript(name: string, value: string): Promise<string> {
    return new Promise((resolve, reject) => {
        execFile("powershell.exe", ["-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File",
            Path.join(import.meta.dirname, name), value], { timeout: Limits.Load }, (problem, output) => {
            if (problem === null) {
                resolve(output);
            } else {
                reject(new Error(`${name} failed.`, { cause: problem }));
            }
        });
    });
}