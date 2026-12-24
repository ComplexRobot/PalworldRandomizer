import type { IHostWindow } from "../UI/Host/IHostWindow.js";
import { IsLinux, IsMac } from "../UI/Shared/System.ts";
import { NewestAnswer } from "./NewestAnswer.ts";
import { WindowDrag } from "./WindowDrag.ts";

/** What a drag needs of Tauri's window. */
type DraggedWindow = ConstructorParameters<typeof WindowDrag>[0];

/** What the UI needs of Tauri's window. Tauri's own declaration loses the types of a listener. */
declare interface IControlledWindow extends DraggedWindow {
    /** Gives the window the title. */
    setTitle(title: string): Promise<void>;

    /** Minimizes the window. */
    minimize(): Promise<void>;

    /** Maximizes the window, or brings a maximized one back. */
    toggleMaximize(): Promise<void>;

    /** Closes the window. */
    close(): Promise<void>;

    /** Whether the window is in full screen. */
    isFullscreen(): Promise<boolean>;

    /** Calls the listener after each change of the size, until the function in the answer is called. */
    onResized(listener: () => void): Promise<() => void>;
}

/** The most pixels between the presses of a double click, on each axis of the screen. */
const _doubleClickReach = 4;

/**
 * Whether the press is the second one of a double click. The web views count the clicks at one place of the window, and
 * a drag takes that place along, so that they also count the press that starts a second drag.
 */
function IsSecondPress(last: MouseEvent | null, press: MouseEvent): boolean {
    return last !== null && press.detail % 2 === 0 && Math.abs(press.screenX - last.screenX) <= _doubleClickReach
        && Math.abs(press.screenY - last.screenY) <= _doubleClickReach;
}

/** The window of the desktop host, through Tauri. */
export class HostWindow implements IHostWindow {
    /** The window as Tauri knows it. */
    private readonly _window: IControlledWindow;

    /** Takes each error of the window. */
    private readonly _fail: (error: unknown) => void;

    /** The last press on the move area. */
    private _lastPress: MouseEvent | null = null;

    /** Whether the system shows the buttons of the window or the UI draws them. */
    public readonly Buttons: IHostWindow["Buttons"] = IsMac() ? "System" : "Drawn";

    /** Whether the UI shows the cursors over the edges that resize the window. */
    public readonly NeedsEdgeCursors = IsLinux();

    /** Controls the window, and hands fail each error of it. */
    public constructor(window: IControlledWindow, fail: (error: unknown) => void) {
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

    /**
     * Calls changed with whether the window is in full screen after each change of its size on macOS, until the
     * returned call. The other systems offer the window no full screen.
     */
    public WatchFullScreen(changed: (isFullScreen: boolean) => void): () => void {
        return IsMac()
            ? this.AskAfterResizes(new NewestAnswer(() => this._window.isFullscreen(), changed)) : () => undefined;
    }

    /**
     * Calls changed with whether the window is maximized, now and after each change of its size, until the returned
     * call.
     */
    public WatchMaximized(changed: (isMaximized: boolean) => void): () => void {
        const state = new NewestAnswer(() => this._window.isMaximized(), changed);
        state.Ask().catch(this._fail);
        return this.AskAfterResizes(state);
    }

    /**
     * Has the system move the window with the pointer from the press of the left button until its release. The second
     * press of a double click maximizes the window or brings it back instead. In WebView2 the style app-region of the
     * move area does both, and the page gets no press there.
     */
    public StartMove(press: MouseEvent): void {
        const last = this._lastPress;
        this._lastPress = press;

        if (IsSecondPress(last, press)) {
            this.ToggleMaximized();
        } else if (IsLinux()) {
            new WindowDrag(this._window, press, this._fail);
        } else {
            this._window.startDragging().catch(this._fail);
        }
    }

    /** Asks for the state after each change of the size of the window, until the returned call. */
    private AskAfterResizes(state: NewestAnswer<boolean>): () => void {
        const listening = this._window.onResized(() => {
            state.Ask().catch(this._fail);
        });
        listening.catch(this._fail);
        return () => {
            state.End();
            listening.then(stop => {
                stop();
            }).catch(this._fail);
        };
    }
}