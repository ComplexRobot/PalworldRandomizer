import { PhysicalPosition, type PhysicalSize } from "@tauri-apps/api/dpi";
import type { IPageView } from "./IPageView.js";

/** What the view needs of Tauri's window. Tauri's own declaration loses the type of the size. */
declare interface ISizedWindow {
    /** The size of the window in the pixels of the screen. */
    innerSize(): Promise<PhysicalSize>;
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

    /** Places the web view in the window. */
    public constructor(webView: IPlacedWebView, window: ISizedWindow) {
        this._webView = webView;
        this._window = window;
    }

    /**
     * Puts the page beside the splash. Its first column stays in the window, because WebKitGTK draws no frame of a page
     * that lies wholly outside.
     */
    public async StepAside(): Promise<void> {
        const size = await this._window.innerSize();
        await this._webView.setPosition(new PhysicalPosition(size.width - 1, 0));
    }

    /** Puts the page over the whole window, whose size it follows from then on, and gives it the keys. */
    public async Cover(): Promise<void> {
        await this._webView.setSize(await this._window.innerSize());
        await this._webView.setPosition(new PhysicalPosition(0, 0));
        await this._webView.setAutoResize(true);
        await this._webView.setFocus();
    }
}