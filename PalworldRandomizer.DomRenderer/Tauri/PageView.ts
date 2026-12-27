import { PhysicalPosition, type PhysicalSize } from "@tauri-apps/api/dpi";
import type { IPageView } from "./IPageView.js";
import { GiveKeys } from "./PageKeys.ts";

/** What the view needs of Tauri's window. Tauri's own declaration loses the type of the size. */
declare interface ISizedWindow {
    /** The size of the window in the pixels of the screen. */
    innerSize(): Promise<PhysicalSize>;

    /** The number of pixels along each side of a point, the unit in which GTK places the web view. */
    scaleFactor(): Promise<number>;

    /** Whether the window is minimized. */
    isMinimized(): Promise<boolean>;
}

/** What the view needs of Tauri's web view. Tauri's own declaration loses the types of the place and the size. */
declare interface IPlacedWebView {
    /** Moves the web view to the place in its window. */
    setPosition(place: PhysicalPosition): Promise<void>;

    /** Gives the web view the size. */
    setSize(size: PhysicalSize): Promise<void>;

    /** Sets whether the web view follows the size of its window. */
    setAutoResize(follows: boolean): Promise<void>;

    /** Gives the web view the keys. */
    setFocus(): Promise<void>;
}

/** The view of the page, through Tauri. */
export class PageView implements IPageView {
    /** The web view with the page. */
    private readonly _webView: IPlacedWebView;

    /** The window that holds the web view. */
    private readonly _window: ISizedWindow;

    /** Takes the web view and the window that holds it. */
    public constructor(webView: IPlacedWebView, window: ISizedWindow) {
        this._webView = webView;
        this._window = window;
    }

    /**
     * Puts the page beside the splash, with the size of the window. Its first column stays in the window, because
     * WebKitGTK soon draws no more frames of a page that lies wholly outside. The column is a point wide, because GTK
     * puts the page at a whole point.
     */
    public async StepAside(): Promise<void> {
        const [size, scale] = await Promise.all([this._window.innerSize(), this._window.scaleFactor()]);
        await this.Place(size, size.width - Math.ceil(scale));
    }

    /** Puts the page over the splash and the whole window. */
    public async Cover(): Promise<void> {
        await this.Place(await this._window.innerSize(), 0);
    }

    /**
     * Keeps the page over the whole window when the size of the window changes, and gives the page the keys. Tauri
     * calculates the share of the window that the page keeps when the page gets its size. That share is wrong when the
     * user minimizes or restores the window meanwhile, so the page gets its size again until the window kept its own.
     */
    public async Attach(): Promise<void> {
        await this._webView.setAutoResize(true);
        await GiveKeys(this._webView, this._window);
        let before: PhysicalSize;
        let after = await this._window.innerSize();

        do {
            before = after;
            await this.Place(before, 0);
            after = await this._window.innerSize();
        } while (after.width !== before.width || after.height !== before.height);
    }

    /** Gives the page the size, and a place that many pixels right of the left edge of the window. */
    private async Place(size: PhysicalSize, left: number): Promise<void> {
        await Promise.all([this._webView.setSize(size), this._webView.setPosition(new PhysicalPosition(left, 0))]);
    }
}