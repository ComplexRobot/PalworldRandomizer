import { IsMac } from "../UI/Shared/System.ts";
import { NormalScale, ScaleAfter } from "./ZoomKeys.ts";

/** What the zoom needs of Tauri's web view. */
declare interface IZoomedWebView {
    /** Draws the page at the scale. */
    setZoom(scale: number): Promise<void>;
}

/** The property of the style sheets that holds the scale of the page. */
const _scaleProperty = "--page-scale";

/**
 * The size of the page, which the user changes with the keys that do so in a browser. The setting zoomHotkeysEnabled of
 * Tauri is no help: WebView2 turns these keys off together with its other browser keys, and the script that Tauri runs
 * on the other systems goes on to ten times the size, at which the window buttons do not fit into the window.
 */
export class PageZoom {
    /** The web view with the page. */
    private readonly _webView: IZoomedWebView;

    /** The page. */
    private readonly _page: Document;

    /** The scale that the user chose. */
    private _scale = NormalScale;

    /** The scale that the web view was last told, if any. */
    private _toldScale: number | undefined;

    /** Whether the web view is being told a scale. */
    private _isTelling = false;

    /** Takes the web view and the page in it. */
    public constructor(webView: IZoomedWebView, page: Document) {
        this._webView = webView;
        this._page = page;
    }

    /** The scale at which the web view draws the page. */
    public get Scale(): number {
        return this._toldScale ?? NormalScale;
    }

    /**
     * Gives the page its normal size, because a web view that loads its page again keeps the scale, and then follows
     * the keys. Leaves out a key that did something else. Hands fail each error of the web view.
     */
    public Attach(fail: (error: unknown) => void): void {
        this.TellScale().catch(fail);
        this._page.addEventListener("keydown", press => {
            const scale = press.defaultPrevented ? undefined : ScaleAfter(press, this._scale, IsMac());

            if (scale !== undefined) {
                press.preventDefault();
                this._scale = scale;
                this.TellScale().catch(fail);
            }
        });
    }

    /**
     * Tells the web view and the style sheets the scale, one after the other, until they have the one that the user
     * chose last. Tauri does not keep the order of calls that run at the same time.
     */
    private async TellScale(): Promise<void> {
        if (this._isTelling) {
            return;
        }

        this._isTelling = true;

        try {
            while (this._toldScale !== this._scale) {
                const scale = this._scale;
                this._page.documentElement.style.setProperty(_scaleProperty, String(scale));
                await this._webView.setZoom(scale);
                this._toldScale = scale;
            }
        } finally {
            this._isTelling = false;
        }
    }
}