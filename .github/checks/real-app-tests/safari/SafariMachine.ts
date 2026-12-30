import Path from "node:path";
import { MacDragSource } from "../mac/MacDragSource.ts";
import { AppServer } from "./AppServer.ts";
import { PageLink } from "./PageLink.ts";
import { SafariBrowser } from "./SafariBrowser.ts";

/** Where the checks find the app and their tools. */
interface ISafariPaths {
    /** The folder with the published browser version. */
    readonly Publication: string;

    /** The folder with the native tools. */
    readonly Tools: string;
}

/** The left side, the top and the size of the window for the drags, which lies below that of Safari. */
const _sourcePlace = [4, 760, 60] as const;

/** A Mac with the real Safari. */
export class SafariMachine {
    /** What the machine did beside its orders so that the checks could go on, for the summary. */
    public readonly Notes: readonly string[] = [];

    /** The link to the page in Safari. */
    public readonly Link: PageLink;

    /** What serves the app. */
    public readonly Server: AppServer;

    /** The window of another program. */
    public readonly Source: MacDragSource;

    /** The path of the program that sends the input. */
    private readonly _helper: string;

    /** Safari, or null while none is open. */
    private _browser: SafariBrowser | null = null;

    /** Serves the publication, whose pages connect to the address of the link. */
    private constructor(paths: ISafariPaths, link: PageLink, address: string) {
        this.Link = link;
        this.Server = new AppServer(paths.Publication, address);
        this.Source = new MacDragSource(Path.join(paths.Tools, "DragSource"), _sourcePlace);
        this._helper = Path.join(paths.Tools, "SafariHelper");
    }

    /** Opens the link and gets the server ready. Safari opens with Renew. */
    public static async Open(paths: ISafariPaths): Promise<SafariMachine> {
        const link = new PageLink();
        return new SafariMachine(paths, link, await link.Open());
    }

    /** Safari. */
    public get Browser(): SafariBrowser {
        if (this._browser === null) {
            throw new Error("Safari is not open.");
        }

        return this._browser;
    }

    /** The last inputs and dialogs of Safari, for the text of a failure. */
    public get History(): string {
        return this._browser?.History ?? "";
    }

    /**
     * Starts Safari with a page without the app and the window of the drags anew. A check that failed can leave a
     * dialog, another tab, a pressed button or a drag behind.
     */
    public async Renew(): Promise<void> {
        const before = this._browser;
        this._browser = null;
        await before?.Quit();
        this.Source.Renew();
        this._browser = await SafariBrowser.Open(this.Link, this._helper, await this.Server.ServeEmptyPage());
    }

    /** Ends everything but Safari. */
    public Close(): void {
        this._browser?.Close();
        this.Source.Close();
        this.Server.Close();
        this.Link.Close();
    }
}