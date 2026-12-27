import type { IUIHost } from "../Host/IUIHost.js";
import type { ISettingsCommands } from "../Settings/ISettingsCommands.ts";
import type { ITabCommands } from "../Tabs/ITabCommands.ts";
import type { IToastCommands } from "../Toasts/IToastCommands.ts";
import { BoxAt } from "./BoxAt.ts";
import { NeedsFile } from "./FileRules.ts";
import { ShowGameFileToasts } from "./GameFileToasts.ts";
import { GameFilesCommands } from "./GameFilesCommands.ts";
import type { IErrorTakers } from "./IErrorTakers.ts";
import type { IGameFilesCommands } from "./IGameFilesCommands.ts";
import { OpenSetup } from "./OpenSetup.ts";

/** Shows Setup once, as soon as the app needs a file. */
function OpenSetupOnNeed(files: IGameFilesCommands, tabs: ITabCommands): void {
    const stop = files.State.subscribe(state => {
        if (NeedsFile(state.Boxes)) {
            stop();
            OpenSetup(tabs);
        }
    });
}

/**
 * Brings back the game files of the last session, without waiting for them, and takes the files that the user drops.
 * Toasts and Setup show from then on what the app needs. Returns the game files, or null when the host offers none.
 */
export function StartGameFiles(host: IUIHost, settings: ISettingsCommands, tabs: ITabCommands, toasts: IToastCommands,
    errors: IErrorTakers): GameFilesCommands | null {
    if (host.GameFiles === null) {
        return null;
    }

    const files = new GameFilesCommands(host.GameFiles, host.GameData, settings, errors);
    ShowGameFileToasts(files, toasts);
    OpenSetupOnNeed(files, tabs);
    host.GameFiles.WatchDrags(drag => files.TakeDrag(drag, drag.Kind === "Left" ? null : BoxAt(drag.Place)));
    files.Start();
    return files;
}