import { Watchers } from "../../../PalworldRandomizer.DomRenderer/Renderer/Watchers.ts";
import { IsInClickReach } from "../../../PalworldRandomizer.DomRenderer/Tauri/WindowDrag.ts";
import type { IHostWindow } from "../../../PalworldRandomizer.DomRenderer/UI/Host/IHostWindow.js";
import { ClosePopUps } from "../../../PalworldRandomizer.DomRenderer/UI/PopUps/ClosePopUps.ts";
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

    /** Whether the window is maximized. */
    private _isMaximized = false;

    /** The last press that was to move the window. */
    private _lastPress: MouseEvent | null = null;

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

    /** Tells after the call that the window is not in full screen, on a Mac alone. */
    public WatchFullScreen(changed: (isFullScreen: boolean) => void): () => void {
        return this._hasFullScreen ? MadeUpWindow.Follow(new Watchers(), () => false, changed)
            : () => undefined;
    }

    /** Tells whether the window is maximized, after the call and after each change. */
    public WatchMaximized(changed: (isMaximized: boolean) => void): () => void {
        return MadeUpWindow.Follow(this._maximized, () => this._isMaximized, changed);
    }

    /**
     * Closes each open list and notes the move. Maximizes the window or brings it back instead for the second press of
     * a double click, which has to be near the first.
     */
    public StartMove(press: MouseEvent): void {
        const last = this._lastPress;
        this._lastPress = press;
        ClosePopUps();

        if (last !== null && press.detail % 2 === 0 && IsInClickReach(last, press)) {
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