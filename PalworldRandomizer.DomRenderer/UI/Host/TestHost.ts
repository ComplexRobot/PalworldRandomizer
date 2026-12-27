import Assert from "node:assert/strict";
import type { IHostWindow } from "./IHostWindow.js";
import type { IUIHost } from "./IUIHost.js";

/**
 * Makes a window whose buttons the UI draws and that adds each command it gets to the list. The changes take the place
 * of its own members.
 */
export function TestWindow(asked: string[], changes: Partial<IHostWindow> = {}): IHostWindow {
    return {
        Buttons: "Drawn",
        NeedsEdgeCursors: false,
        SetTitle: title => asked.push(`Title ${title}`),
        Minimize: () => asked.push("Minimize"),
        ToggleMaximized: () => asked.push("ToggleMaximized"),
        Close: () => asked.push("Close"),
        WatchFullScreen: () => () => undefined,
        WatchMaximized: () => () => undefined,
        StartMove: press => asked.push(`Move ${press.type}`),
        ...changes,
    };
}

/**
 * Makes the host of a browser that lets .NET run, which fails the test on an error. The changes take the place of its
 * own members.
 */
export function TestHost(changes: Partial<IUIHost> = {}): IUIHost {
    return {
        Window: null, DotNet: null, DotNetStart: null, Settings: null, ReportError: Assert.fail, ...changes,
    };
}