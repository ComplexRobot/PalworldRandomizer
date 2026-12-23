import type { Window as TauriWindow } from "@tauri-apps/api/window";
import { MaximizeButtonId } from "../UI/Window/MaximizeButtonId.ts";

/** How far the button of the plugin reaches beyond what the plugin measures, in its pixels on each side. */
declare interface IPadding {
    /** The distance on the left side. */
    readonly left: number;

    /** The distance on the right side. */
    readonly right: number;

    /** The distance at the top. */
    readonly top: number;

    /** The distance at the bottom. */
    readonly bottom: number;
}

/** What the page calls of tauri-plugin-snap-layout. */
declare interface ISnapPlugin {
    /** Lays the invisible maximize button of the plugin over the element with the id. */
    attach(id: string): void;

    /** Changes the padding and places the button of the plugin again. */
    changePadding(padding: IPadding): void;
}

/** The page's own window, to which the plugin adds its functions on Windows 11 alone. */
declare interface IPluginWindow extends Window {
    /** The functions of the plugin. */
    readonly snapLayout?: ISnapPlugin;
}

/** The height of the edge at the top that resizes the window, in the pixels of a screen without scaling. */
const _edgeHeight = 4;

/**
 * The padding before and after the page's button on one axis. The plugin rounds the start and the size of the button in
 * pixels of the page, adds the padding, multiplies by the scale of the screen alone and rounds again. The scale of the
 * page also holds the text size of Windows, so the padding makes up for the difference. The plugin's button then starts
 * the inset after the page's button and ends with it, or as little inside it as the pixels of the plugin allow.
 */
function PaddingOf(start: number, size: number, inset: number, pageScale: number,
    screenScale: number): readonly [number, number] {
    const placed = Math.ceil((Math.round(start * pageScale) - 0.5) / screenScale) + inset;
    const room = Math.round((start + size) * pageScale) - Math.round(placed * screenScale);
    const before = Math.round(start) - placed;
    return [before, Math.ceil((room + 0.5) / screenScale) - 1 - Math.round(size) - before];
}

/**
 * Keeps the invisible maximize button of tauri-plugin-snap-layout over the one that the page draws. Windows 11 shows
 * its snap layouts there, and the plugin takes the clicks.
 */
class SnapLayouts {
    /** The window as Tauri knows it. */
    private readonly _window: TauriWindow;

    /** The plugin. */
    private readonly _plugin: ISnapPlugin;

    /** The button that the page draws. */
    private readonly _button: HTMLElement;

    /** The scale of the screen, by which the plugin multiplies. */
    private _screenScale = 1;

    /** Whether the window is maximized, so that no edge resizes it. */
    private _isMaximized = false;

    /** The number of times that the state of the window was asked for. */
    private _reads = 0;

    /** Lays the button of the plugin over the button of the page. */
    public constructor(window: TauriWindow, plugin: ISnapPlugin, button: HTMLElement) {
        this._window = window;
        this._plugin = plugin;
        this._button = button;
    }

    /** Places the button of the plugin, and again after each change of the page, the text size or the screen. */
    public async Attach(fail: (error: unknown) => void): Promise<void> {
        await this.ReadWindow();
        this._plugin.attach(MaximizeButtonId);

        /** Places the button for the window as last read, and again once the window is read anew. */
        const follow = (): void => {
            this.Place();
            this.ReadWindow().catch(fail);
        };
        window.addEventListener("resize", follow);
        new ResizeObserver(follow).observe(this._button, { box: "device-pixel-content-box" });
        await this._window.onScaleChanged(follow);
    }

    /** Reads the state of the window and places the button for it, unless a later read began by then. */
    private async ReadWindow(): Promise<void> {
        this._reads++;
        const read = this._reads;
        const [screenScale, isMaximized] = await Promise.all([this._window.scaleFactor(), this._window.isMaximized()]);

        if (read === this._reads) {
            this._screenScale = screenScale;
            this._isMaximized = isMaximized;
            this.Place();
        }
    }

    /** Places the button of the plugin over that of the page, below the edge that resizes the window. */
    private Place(): void {
        const bounds = this._button.getBoundingClientRect();
        const edge = this._isMaximized ? 0 : _edgeHeight;
        const [left, right] = PaddingOf(bounds.left, bounds.width, 0, devicePixelRatio, this._screenScale);
        const [top, bottom] = PaddingOf(bounds.top, bounds.height, edge, devicePixelRatio, this._screenScale);
        this._plugin.changePadding({ left, right, top, bottom });
    }
}

/** Lets Windows 11 show its snap layouts over the page's maximize button. Other systems have no plugin to ask. */
export async function ShowSnapLayouts(frame: TauriWindow, fail: (error: unknown) => void): Promise<void> {
    const page: IPluginWindow = window;
    const button = document.getElementById(MaximizeButtonId);

    if (page.snapLayout !== undefined && button !== null) {
        await new SnapLayouts(frame, page.snapLayout, button).Attach(fail);
    }
}