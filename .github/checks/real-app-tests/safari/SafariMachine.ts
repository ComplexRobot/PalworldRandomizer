import Path from "node:path";
import type { IDragSource } from "../driver/IDragSource.ts";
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
    /** The link to the page in Safari. */
    public readonly Link: PageLink;

    /** What serves the app. */
    public readonly Server: AppServer;

    /** The window of another program. */
    public readonly Source: IDragSource;

    /** Ends the program with that window. */
    private readonly _closeSource: () => void;

    /** The program that sends the input. */
    private readonly _helper: string;

    /** Safari. */
    private _browser: SafariBrowser | null = null;

    /** Serves the publication, whose pages use the link. */
    private constructor(paths: ISafariPaths, link: PageLink) {
        const source = new MacDragSource(Path.join(paths.Tools, "DragSource"), _sourcePlace);
        this.Link = link;
        this.Server = new AppServer(paths.Publication, link.Address);
        this.Source = source;
        this._closeSource = () => {
            source.Close();
        };
        this._helper = Path.join(paths.Tools, "SafariHelper");
    }

    /** Opens Safari with a page without the app. */
    public static async Open(paths: ISafariPaths): Promise<SafariMachine> {
        const link = new PageLink();
        await link.Open();
        const machine = new SafariMachine(paths, link);
        await machine.Renew();
        return machine;
    }

    /** Safari. */
    public get Browser(): SafariBrowser {
        if (this._browser === null) {
            throw new Error("Safari is not open.");
        }

        return this._browser;
    }

    /** Starts Safari anew. A check that failed can leave a dialog, another tab or a pressed button behind. */
    public async Renew(): Promise<void> {
        await this._browser?.Quit();
        this._browser = await SafariBrowser.Open(this.Link, this._helper, await this.Server.ServeEmptyPage());
    }

    /** Ends everything but Safari. */
    public Close(): void {
        this._browser?.Close();
        this._closeSource();
        this.Server.Close();
        this.Link.Close();
    }
}