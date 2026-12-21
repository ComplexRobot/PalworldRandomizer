import { contextBridge, ipcRenderer } from "electron";
import { Channels } from "./Channels.ts";
import type { IPageBridge } from "./PageBridge.js";

/** The text that a message of IPC carries, which must be a string. */
function TextOf(message: unknown): string {
    if (typeof message !== "string") {
        throw new Error(`The main process sent ${String(message)}, which is no text.`);
    }

    return message;
}

/** The calls that the page gets, which carry its messages to the main process over IPC. */
const _bridge: IPageBridge = {
    Send(message) {
        ipcRenderer.send(Channels.Report, message);
    },
    Ask: message => TextOf(ipcRenderer.sendSync(Channels.Ask, message)),
    Fail(text) {
        ipcRenderer.send(Channels.Fail, text);
    },
    Restyle(style) {
        ipcRenderer.send(Channels.Restyle, style.Color, style.SymbolColor, style.Height);
    },
    Listen(apply) {
        ipcRenderer.on(Channels.Update, (...values: readonly unknown[]) => {
            apply(TextOf(values[1]));
        });
        ipcRenderer.send(Channels.Ready);
    },
};

contextBridge.exposeInMainWorld("PalworldHost" satisfies keyof Window, _bridge);
