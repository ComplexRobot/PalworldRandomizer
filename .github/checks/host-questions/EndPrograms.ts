import { type ChildProcess, spawnSync } from "node:child_process";
import { EndProcess } from "../real-app-tests/driver/EndProcess.ts";
import { CommandLimit, OutputOf } from "./OutputOf.ts";

/** The name of the .NET program of the app. */
const _dotNet = "PalworldRandomizer.AppProcess";

/** The numbers of the .NET programs that the app of the number started. Windows knows them also after its end. */
function DotNetsOnWindows(app: number): readonly number[] {
    const query = `ParentProcessId=${String(app)} AND Name=''${_dotNet}.exe''`;
    const command = `(Get-CimInstance Win32_Process -Filter '${query}').ProcessId`;
    return (OutputOf("powershell", ["-NoProfile", "-Command", command]).match(/\d+/g) ?? []).map(Number);
}

/**
 * Ends the .NET program that the app of the number started, which has to lead a group on Linux and macOS. Ends each one
 * of that name on Windows, where the look for the programs of one app can take seconds.
 */
export function EndDotNet(app: number): void {
    if (process.platform === "win32") {
        OutputOf("taskkill", ["/F", "/IM", `${_dotNet}.exe`]);
    } else {
        OutputOf("pkill", ["-KILL", "-g", String(app), "-f", _dotNet]);
    }
}

/**
 * Ends the app and every program that it started. Of an app that ended before on Windows, ends the .NET alone, which
 * lives on when it hangs. The app has to lead a group on Linux and macOS, to which its programs belong.
 */
export function EndPrograms(app: ChildProcess): void {
    const { pid: id, exitCode: code, signalCode: signal } = app;

    if (id === undefined) {
        return;
    }

    if (process.platform !== "win32") {
        EndProcess(-id);
        return;
    }

    if (code === null && signal === null) {
        // Ends the web view too. Fails for an app that ended just now, whose .NET the last line ends.
        spawnSync("taskkill", ["/F", "/T", "/PID", String(id)], { stdio: "ignore", timeout: CommandLimit });
        // Ends the app alone when taskkill did not, because the driver waits for its end.
        app.kill("SIGKILL");
    }

    DotNetsOnWindows(id).forEach(EndProcess);
}