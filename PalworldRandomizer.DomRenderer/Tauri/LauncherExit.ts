import type { TerminatedPayload } from "@tauri-apps/plugin-shell";

/**
 * The last bytes of the exit codes with which the launcher of a .NET program ends when it finds no .NET for the program
 * or cannot load the one that it found, from the file host-error-codes.md of the .NET runtime. The codes that blame the
 * program itself are not among them.
 */
const _unfitDotNetCodes: readonly number[] = [
    0x82, 0x83, 0x84, 0x87, 0x88, 0x89, 0x8B, 0x8C, 0x8E, 0x93, 0x96,
];

/** The bits of the last byte of an exit code. */
const _lastByte = 0xFF;

/** The number of those bits. */
const _byteLength = 8;

/** What stands before the last byte of a code of the launcher: nothing on Linux and macOS, and this on Windows. */
const _codeStarts: readonly number[] = [0, 0x800080];

/** Whether the process ended because its launcher found no .NET that works, and not by an error of the program. */
export function LacksFittingDotNet(end: TerminatedPayload): boolean {
    return end.code !== null && _codeStarts.includes(end.code >>> _byteLength)
        && _unfitDotNetCodes.includes(end.code & _lastByte);
}