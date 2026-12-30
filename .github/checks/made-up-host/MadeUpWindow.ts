import { Watchers } from "../../../PalworldRandomizer.DomRenderer/Renderer/Watchers.ts";
import type { IHostWindow } from "../../../PalworldRandomizer.DomRenderer/UI/Host/IHostWindow.js";
import type { MadeUpSystem } from "./MadeUpSystem.ts";

/** The window of the made-up desktop app, whose changes a test brings about as the user and the system do. */
export class MadeUpWindow implements IHostWindow {
    /** Whether the system shows the buttons of the window or the UI draws them. */
    public readonly Buttons: IHostWindow["Buttons"];

    /** Whether the UI shows the cursors over the edges of the window. */
    public readonly NeedsEdgeCursors: boolean;

    /** Whether the system has a full screen for the window. */
    private readonly _hasFullScreen: boolean;

    /** What the UI asked the window for, in its order, each as the name of the member and what it got. */
    private readonly _asked: string[] = [];

    /** Take whether the window is maximized. */
    private readonly _maximized = new Watchers<boolean>();

    /** Take whether the window is in full screen. */
    private readonly _fullScreen = new Watchers<boolean>();

    /** Whether the window is maximized. */
    private _isMaximized = false;

    /** Whether the window is in full screen. */
    private _isFullScreen = false;

    /** Whether the UI got a press that was to move the window. */
    private _wasPressed = false;

    /** Opens a window as the system has it. */
    public constructor(system: MadeUpSystem) {
        this.Buttons = system === "Mac" ? "System" : "Drawn";
        this.NeedsEdgeCursors = system === "Linux";
        this._hasFullScreen = system === "Mac";
    }

    /** What the UI asked the window for, in its order, such as Minimize or SetTitle Palworld Randomizer. */
    public get Asked(): readonly string[] {
        return this._asked;
    }

    /** Notes the title. */
    public SetTitle(title: string): void {
        this._asked.push(`SetTitle ${title}`);
    }

    /** Notes the wish. */
    public Minimize(): void {
        this._asked.push("Minimize");
    }

    /** Maximizes the window, or brings a maximized one back, and tells that after the call. */
    public ToggleMaximized(): void {
        this._asked.push("ToggleMaximized");
        this.SetMaximized(!this._isMaximized);
    }

    /** Notes the wish. */
    public Close(): void {
        this._asked.push("Close");
    }

    /** Tells whether the window is in full screen, after the call and after each change, on a Mac alone. */
    public WatchFullScreen(changed: (isFullScreen: boolean) => void): () => void {
        return this._hasFullScreen ? MadeUpWindow.Follow(this._fullScreen, () => this._isFullScreen, changed)
            : () => undefined;
    }

    /** Tells whether the window is maximized, after the call and after each change. */
    public WatchMaximized(changed: (isMaximized: boolean) => void): () => void {
        return MadeUpWindow.Follow(this._maximized, () => this._isMaximized, changed);
    }

    /** Notes the move, or maximizes the window or brings it back for the second press of a double click. */
    public StartMove(press: MouseEvent): void {
        const isSecond = this._wasPressed && press.detail % 2 === 0;
        this._wasPressed = true;

        if (isSecond) {
            this.ToggleMaximized();
        } else {
            this._asked.push("StartMove");
        }
    }

    /** Maximizes the window or brings it back, as the user does by the system. */
    public SetMaximized(isMaximized: boolean): void {
        this._isMaximized = isMaximized;
        queueMicrotask(() => {
            this._maximized.Tell(this._isMaximized);
        });
    }

    /** Brings the window into full screen or out of it, as the user does by the system. */
    public SetFullScreen(isFullScreen: boolean): void {
        if (!this._hasFullScreen) {
            throw new Error("Only the window on a Mac has a full screen.");
        }

        this._isFullScreen = isFullScreen;
        queueMicrotask(() => {
            this._fullScreen.Tell(this._isFullScreen);
        });
    }

    /** Hands the callback the present state after the call, and each later one until the returned call. */
    private static Follow(watchers: Watchers<boolean>, present: () => boolean,
        changed: (state: boolean) => void): () => void {
        let isWatching = true;
        const end = watchers.Add(changed);
        queueMicrotask(() => {
            if (isWatching) {
                changed(present());
            }
        });
        return () => {
            isWatching = false;
            end();
        };
    }
}