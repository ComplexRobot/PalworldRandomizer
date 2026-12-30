import type { MadeUpSystem } from "../made-up-host/MadeUpSystem.ts";

/** Where the desktop app runs on this computer. */
export function DesktopSystem(): MadeUpSystem {
    return process.platform === "win32" ? "Windows" : process.platform === "darwin" ? "Mac" : "Linux";
}