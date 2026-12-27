import type { IHostWindow } from "../UI/Host/IHostWindow.js";
import { ClosePopUps } from "../UI/PopUps/ClosePopUps.ts";
import { IsLinux, IsMac } from "../UI/Shared/System.ts";
import { NewestAnswer } from "./NewestAnswer.ts";
import { IsInClickReach, WindowDrag } from "./WindowDrag.ts";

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

    /** Has the system move the window with the pointer until the release of the button. */
    startDragging(): Promise<void>;

    /** Whether the window is in full screen. */
    isFullscreen(): Promise<boolean>;

    /** Calls the listener after each change of the size, until the function in the answer is called. */
    onResized(listener: () => void): Promise<() => void>;
}

/**
 * Whether the press is the second one of a double click. The web views count the clicks at one place of the window, and
 * a drag takes that place along, so that they also count the press that starts a second drag.
 */
function IsSecondPress(last: MouseEvent | null, press: MouseEvent): boolean {
    return last !== null && press.detail % 2 === 0 && IsInClickReach(last, press);
}

/** The window of the desktop host, through Tauri. */
export class HostWindow implements IHostWindow {
    /** The window as Tauri knows it. */
    private readonly _window: IControlledWindow;

    /** Takes each error of the window. */
    private readonly _fail: (error: unknown) => void;

    /** The last press that was to move the window. */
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
     * Calls changed with whether the window is in full screen, now and after each change of its size on macOS, until
     * the returned call. The other systems offer the window no full screen.
     */
    public WatchFullScreen(changed: (isFullScreen: boolean) => void): () => void {
        return IsMac()
            ? this.Follow(new NewestAnswer(() => this._window.isFullscreen(), changed)) : () => undefined;
    }

    /**
     * Calls changed with whether the window is maximized, now and after each change of its size, until the returned
     * call.
     */
    public WatchMaximized(changed: (isMaximized: boolean) => void): () => void {
        return this.Follow(new NewestAnswer(() => this._window.isMaximized(), changed));
    }

    /**
     * Has the system move the window with the pointer until the release of the left button, on macOS from the press on
     * and on the other systems once the pointer is too far from it for a click. The second press of a double click
     * maximizes the window or brings it back instead. In WebView2 the style app-region of the move area does both while
     * no list or menu is open, although the page gets the first press of a double click there too. Closes each open
     * list, which the browser does only at the release, because the system can keep that from the page.
     */
    public StartMove(press: MouseEvent): void {
        const last = this._lastPress;
        this._lastPress = press;
        ClosePopUps();

        if (IsSecondPress(last, press)) {
            this.ToggleMaximized();
        } else if (!IsMac()) {
            new WindowDrag(this._window, press, this._fail);
        } else {
            this._window.startDragging().catch(this._fail);
        }
    }

    /** Asks for the state now and after each change of the size of the window, until the returned call. */
    private Follow(state: NewestAnswer<boolean>): () => void {
        /** Asks for the state. */
        const ask = (): void => {
            state.Ask().catch(this._fail);
        };
        const listening = this._window.onResized(ask);
        listening.then(ask).catch(this._fail);
        return () => {
            state.End();
            listening.then(stop => {
                stop();
            }).catch(this._fail);
        };
    }
}