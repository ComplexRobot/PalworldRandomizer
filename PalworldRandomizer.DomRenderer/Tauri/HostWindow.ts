import type { Window as TauriWindow } from "@tauri-apps/api/window";
import type { IHostWindow } from "../UI/Host/IHostWindow.js";
import type { WindowEdge } from "../UI/Host/WindowEdge.js";
import { IsMac } from "../UI/Shared/System.ts";
import { WindowDrag } from "./WindowDrag.ts";

/** The window of the desktop host, through Tauri. */
export class HostWindow implements IHostWindow {
    /** The window as Tauri knows it. */
    private readonly _window: TauriWindow;

    /** Takes each error of the window. */
    private readonly _fail: (error: unknown) => void;

    /** The side of the window that holds its buttons. */
    public readonly ButtonSide: IHostWindow["ButtonSide"] = IsMac() ? "Left" : "Right";

    /** Controls the window, and hands fail each error of it. */
    public constructor(window: TauriWindow, fail: (error: unknown) => void) {
        this._window = window;
        this._fail = fail;
    }

    /** Gives the window the title, which the system shows for it. */
    public SetTitle(title: string): void {
        this._window.setTitle(title).catch(this._fail);
    }

    /** Minimizes the window. */
    public Minimize(): void {
        this._window.minimize().catch(this._fail);
    }

    /** Maximizes the window, or brings a maximized one back to its place and size. */
    public ToggleMaximized(): void {
        this._window.toggleMaximize().catch(this._fail);
    }

    /** Closes the window, which ends the app. */
    public Close(): void {
        this._window.close().catch(this._fail);
    }

    /** Moves the window with the pointer from the press of the left button until its release. */
    public StartMove(press: PointerEvent): void {
        new WindowDrag(this._window, press, [], this._fail);
    }

    /** Moves the edges of the window with the pointer from the press of the left button until its release. */
    public StartResize(press: PointerEvent, edges: readonly WindowEdge[]): void {
        new WindowDrag(this._window, press, edges, this._fail);
    }
}