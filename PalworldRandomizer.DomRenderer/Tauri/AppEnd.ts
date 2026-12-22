import type { TerminatedPayload } from "@tauri-apps/plugin-shell";
import type { IHostWindow } from "./DesktopHost.ts";
import { ShowMessage } from "./Message.ts";

/**
 * The last byte of the exit codes 0x80008083 and 0x80008096, with which the launcher of a .NET program ends on a system
 * without .NET and on one without the version that the program needs. Linux and macOS keep that byte alone.
 */
const _missingRuntimeCodes: readonly number[] = [0x83, 0x96];

/** The bits of the last byte of an exit code. */
const _lastByte = 0xFF;

/** Whether the app's process ended because its launcher found no .NET for it. */
function IsRuntimeMissing(end: TerminatedPayload): boolean {
    return end.code !== null && _missingRuntimeCodes.includes(end.code & _lastByte);
}

/** Tells the user why the app's process ended by itself, and what to do. */
export function ShowEnd(window: IHostWindow, end: TerminatedPayload): void {
    if (IsRuntimeMissing(end)) {
        ShowMessage(window, "Palworld Randomizer needs .NET 11", "Install the .NET Runtime 11 from "
            + "https://dotnet.microsoft.com/download/dotnet/11.0 and then start Palworld Randomizer again.");
        return;
    }

    ShowMessage(window, "Palworld Randomizer stopped", "The part of the app that works on the game files ended with "
        + `the exit code ${String(end.code ?? end.signal)}. Start Palworld Randomizer again.`);
}