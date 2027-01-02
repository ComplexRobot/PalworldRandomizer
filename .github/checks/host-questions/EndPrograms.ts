import { type ChildProcess, spawnSync } from "node:child_process";
import { DotNetName } from "../real-app-tests/driver/DotNetName.ts";
import { EndProcess } from "../real-app-tests/driver/EndProcess.ts";
import { CommandLimit, OutputOf } from "./OutputOf.ts";

/** The numbers of the .NET programs that the app of the number started. Windows knows them also after its end. */
function DotNetsOnWindows(id: number): readonly number[] {
    const query = `ParentProcessId=${String(id)} AND Name=''${DotNetName}.exe''`;
    const command = `(Get-CimInstance Win32_Process -Filter '${query}').ProcessId`;
    return (OutputOf("powershell", ["-NoProfile", "-Command", command]).match(/\d+/g) ?? []).map(Number);
}

/**
 * Ends the .NET program that the app of the number started, which has to lead a group on Linux and macOS. Ends each one
 * of that name on Windows, where the look for the programs of one app can take seconds.
 */
export function EndDotNet(id: number): void {
    if (process.platform === "win32") {
        OutputOf("taskkill", ["/F", "/IM", `${DotNetName}.exe`]);
    } else {
        OutputOf("pkill", ["-KILL", "-g", String(id), "-f", DotNetName]);
    }
}

/** Whether the app has ended, by itself or by a signal. */
export function HasEnded(app: ChildProcess): boolean {
    return app.exitCode !== null || app.signalCode !== null;
}

/**
 * Ends the app and every program that it started. Of an app that ended before on Windows, ends the .NET alone, which
 * lives on when it hangs. The app has to lead a group on Linux and macOS, to which its programs belong.
 */
export function EndPrograms(app: ChildProcess): void {
    const { pid: id } = app;

    if (id === undefined) {
        return;
    }

    if (process.platform !== "win32") {
        EndProcess(-id);
        return;
    }

    if (!HasEnded(app)) {
        // Ends the web view too. Fails for an app that ended just now, whose .NET the last line ends.
        spawnSync("taskkill", ["/F", "/T", "/PID", String(id)], { stdio: "ignore", timeout: CommandLimit });
        // Ends the app alone when taskkill did not, because the driver waits for its end.
        app.kill("SIGKILL");
    }

    DotNetsOnWindows(id).forEach(EndProcess);
}