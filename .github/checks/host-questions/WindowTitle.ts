import { execFileSync } from "node:child_process";

/** What the command writes. */
function OutputOf(program: string, given: readonly string[]): string {
    return execFileSync(program, given, { encoding: "utf8" });
}

/** The title in the properties of a window of the process, or null when it is one of another process. */
function TitleIn(properties: string, process: number): string | null {
    return new RegExp(`_NET_WM_PID.* = ${String(process)}$`, "m").test(properties)
        ? /_NET_WM_NAME.* = "(.*)"/.exec(properties)?.[1] ?? "" : null;
}

/**
 * The title that the system shows for the window of the process, on Windows and on Linux. macOS tells the titles only a
 * program that may record the screen.
 */
export function ReadWindowTitle(id: number): string {
    if (process.platform === "win32") {
        return OutputOf("powershell", ["-NoProfile", "-Command", `(Get-Process -Id ${String(id)}).MainWindowTitle`])
            .trim();
    }

    const windows = OutputOf("xprop", ["-root", "_NET_CLIENT_LIST"]).match(/0x[\da-f]+/g) ?? [];
    return windows.map(window => TitleIn(OutputOf("xprop", ["-id", window, "_NET_WM_PID", "_NET_WM_NAME"]), id))
        .find(title => title !== null) ?? "no window";
}