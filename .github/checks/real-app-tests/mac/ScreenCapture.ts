import type { ICommand } from "../driver/ICommand.ts";

/** What saves a picture of the whole screen in the PNG file without a sound. */
export function ScreenCapture(file: string): ICommand {
    return { Program: "screencapture", Arguments: ["-x", file] };
}