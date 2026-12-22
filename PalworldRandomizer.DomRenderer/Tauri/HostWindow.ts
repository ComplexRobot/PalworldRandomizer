import type { Window as TauriWindow } from "@tauri-apps/api/window";
import type { IHostWindow, WindowButtonSide } from "./DesktopHost.ts";
import { WindowMove } from "./WindowMove.ts";

/** The value of button of a pointer event for the left button. */
const _leftButton = 0;

/** What the name of the browser holds in every web view of macOS. */
const _macName = "Mac OS X";

/** The window of the desktop host, through Tauri. */
export class HostWindow implements IHostWindow {
    /** The window as Tauri knows it. */
    private readonly _window: TauriWindow;

    /** Takes each error of the window. */
    private readonly _fail: (error: unknown) => void;

    /** Settles once the page was told of each change of the window's size so far. */
    private _told: Promise<void> = Promise.resolve();

    /** The side of the window that holds its buttons. */
    public readonly ButtonSide: WindowButtonSide = navigator.userAgent.includes(_macName) ? "Left" : "Right";

    /** Controls the window, and hands fail each error of it. */
    public constructor(window: TauriWindow, fail: (error: unknown) => void) {
        this._window = window;
        this._fail = fail;
    }

    /** Shows the window, which the host opens hidden. */
    public Show(): void {
        this._window.show().catch(this._fail);
    }

    /** Minimizes the window. */
    public Minimize(): void {
        this._window.minimize().catch(this._fail);
    }

    /** Maximizes the window. */
    public Maximize(): void {
        this._window.maximize().catch(this._fail);
    }

    /** Brings the maximized window back to its place and size. */
    public Restore(): void {
        this._window.unmaximize().catch(this._fail);
    }

    /** Closes the window, which ends the app. */
    public Close(): void {
        this._window.close().catch(this._fail);
    }

    /** Gives the window a shadow. */
    public AddShadow(): void {
        this._window.setShadow(true).catch(this._fail);
    }

    /** Moves the window with the pointer from the press of the left button until its release. */
    public StartMove(press: PointerEvent): void {
        if (press.button === _leftButton && press.target instanceof Element) {
            new WindowMove(this._window, press, press.target, this._fail);
        }
    }

    /** Tells whether the window is maximized each time its size changed, in the order of the changes. */
    public WatchMaximized(tell: (isMaximized: boolean) => void): void {
        this._window.onResized(() => {
            this._told = this._told.then(async () => {
                tell(await this._window.isMaximized());
            }).catch(this._fail);
        }).catch(this._fail);
    }
}