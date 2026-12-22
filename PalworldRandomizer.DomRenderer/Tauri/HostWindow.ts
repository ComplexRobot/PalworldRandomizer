import { getCurrentWindow } from "@tauri-apps/api/window";
import { WindowMove } from "./WindowMove.ts";

/** The side of the window that holds its buttons. */
export type WindowButtonSide = "Left" | "Right";

/** The value of button of a pointer event for the left button. */
const _leftButton = 0;

/** The word in the name of the browser that every web view of macOS has. */
const _macName = "Macintosh";

/** The frameless window of the desktop host, whose edges the system or Tauri itself resizes. */
export class HostWindow {
    /** The window as Tauri knows it. */
    private readonly _window = getCurrentWindow();

    /** Settles once the app knows whether the window was maximized at each change of its size so far. */
    private _told: Promise<void> = Promise.resolve();

    /** The side of the window that holds its buttons. */
    public readonly ButtonSide: WindowButtonSide = navigator.userAgent.includes(_macName) ? "Left" : "Right";

    /** Minimizes the window. */
    public Minimize(): void {
        void this._window.minimize();
    }

    /** Maximizes the window. */
    public Maximize(): void {
        void this._window.maximize();
    }

    /** Brings the maximized window back to its place and size. */
    public Restore(): void {
        void this._window.unmaximize();
    }

    /** Closes the window, which ends the app. */
    public Close(): void {
        void this._window.close();
    }

    /** Gives the window a shadow, which Tauri draws as a border on Windows. */
    public AddShadow(): void {
        void this._window.setShadow(true);
    }

    /** Moves the window with the pointer from the press of the left button until its release. */
    public StartMove(press: PointerEvent): void {
        if (press.button === _leftButton && press.target instanceof Element) {
            new WindowMove(this._window, press, press.target);
        }
    }

    /** Tells whether the window is maximized each time its size changed. */
    public WatchMaximized(tell: (isMaximized: boolean) => void): void {
        void this._window.onResized(() => {
            this._told = this._told.then(async () => {
                tell(await this._window.isMaximized());
            });
        });
    }
}