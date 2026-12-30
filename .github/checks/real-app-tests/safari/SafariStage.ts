import { copyFileSync, mkdtempSync, rmSync } from "node:fs";
import { homedir } from "node:os";
import Path from "node:path";
import { App } from "../driver/App.ts";
import type { IDragSource } from "../driver/IDragSource.ts";
import type { IJsonReader } from "../driver/IJsonReader.ts";
import type { IPageProbe } from "../driver/IPageProbe.ts";
import type { IRepeatedInput } from "../driver/IRepeatedInput.ts";
import { Limits } from "../driver/Limits.ts";
import { RepeatInput } from "../driver/RepeatInput.ts";
import { GameFileNames } from "../driver/UserData.ts";
import { Within } from "../driver/Waits.ts";
import { PageGone } from "./PageLink.ts";
import type { SafariBrowser } from "./SafariBrowser.ts";
import type { SafariMachine } from "./SafariMachine.ts";

/** The probe, for the functions that run in the page. */
declare const probe: IPageProbe;

/** Ignores that a page went away, which a script that leaves the page can hear before its answer. */
function IgnoreEndOfPage(error: unknown): void {
    const reason = error instanceof Error && error.cause !== undefined ? error.cause : error;

    if (!(reason instanceof Error) || reason.message !== PageGone) {
        throw error;
    }
}

/** What a check in Safari gets: a page without any data from before, and the two files of the game. */
export class SafariStage {
    /** Safari, with its dialog. */
    public readonly Browser: SafariBrowser;

    /** The app in the page. */
    public readonly App: App;

    /** The window of another program. */
    public readonly Source: IDragSource;

    /** The machine. */
    private readonly _machine: SafariMachine;

    /** The folder of the check. The dialog takes no path in a folder that hides, so it lies in that of the user. */
    private readonly _folder = mkdtempSync(Path.join(homedir(), "safari-"));

    /** The number of pages that the check opened. */
    private _pageCount = 0;

    /** How often the check repeated input to a dialog. */
    private _repeatCount = 0;

    /** Opens the stage of one try of a check. */
    public constructor(machine: SafariMachine, madeUpFiles: string) {
        this._machine = machine;
        this.Browser = machine.Browser;
        this.App = new App(machine.Browser);
        this.Source = machine.Source;
        copyFileSync(Path.join(madeUpFiles, "archive.pak"), this.GameFile("Archive"));
        copyFileSync(Path.join(madeUpFiles, "mappings.usmap"), this.GameFile("Mappings"));
    }

    /** How often the check loaded the app. */
    public get PageCount(): number {
        return this._pageCount;
    }

    /** How often the check repeated input to a dialog. */
    public get RepeatCount(): number {
        return this._repeatCount;
    }

    /** The path of the file of the game. */
    public GameFile(name: keyof typeof GameFileNames): string {
        return Path.join(this._folder, GameFileNames[name]);
    }

    /** Opens the app under an address of its own, where a user is new, and gives the page the keys. */
    public async Open(): Promise<void> {
        const address = await this._machine.Server.Serve();
        await this.Load(() => this.App.Page((place: string) => {
            setTimeout(() => {
                location.href = place;
            });
        }, address));
        await this.FindPage();
    }

    /** Does what loads the page again, and returns once the new page shows the app. */
    public async Load(act: () => Promise<unknown>): Promise<void> {
        const { Link: link } = this._machine;
        const before = link.PageCount;
        this._pageCount++;
        await Within(Limits.Load, "the order to load a page", act()).catch(IgnoreEndOfPage);
        await this.WaitForPage(() => link.PageCount > before);
        await this.WaitForApp();
    }

    /** Sends the input to the dialog until it had its effect. */
    public async Repeat(input: IRepeatedInput): Promise<void> {
        await RepeatInput(this.App, input, problem => {
            this._repeatCount++;
            console.log(`Repeats an input: ${String(problem)}`);
        });
    }

    /** Removes the folder. */
    public Close(): void {
        rmSync(this._folder, { recursive: true });
    }

    /** Waits until the link to the pages passes the test. */
    private async WaitForPage(test: () => boolean): Promise<void> {
        const { Link: link } = this._machine;
        const { promise: loaded, resolve } = Promise.withResolvers<null>();

        /** Looks at the link. */
        function Look(): void {
            if (test()) {
                resolve(null);
            }
        }

        const stop = link.Follow(Look);
        Look();

        try {
            await Within(Limits.Load, "a new page", loaded);
        } finally {
            stop();
        }
    }

    /**
     * Waits until the page is isolated and shows Setup. The first page of an address loads itself once more, when its
     * service worker is there. Each new page lacks the files of the game, so the app opens Setup a moment after the
     * first tab, and would do so over what a check opened before that.
     */
    private async WaitForApp(): Promise<void> {
        let isThere = false;

        while (!isThere) {
            await this.WaitForPage(() => this._machine.Link.HasPage);
            isThere = await this.App.UntilFor(Limits.Load, "the isolated app with Setup", () => crossOriginIsolated
                && document.querySelector(".splash-close") !== null && probe.FileBoxes().length > 0)
                .catch((error: unknown) => {
                    IgnoreEndOfPage(error);
                    return false;
                });
        }
    }

    /** Learns from a move of the pointer where the page lies on the screen, which depends on the bars of Safari. */
    private async FindPage(): Promise<void> {
        const [middle, bottom, width, height] = await this.App.Page(() => {
            addEventListener("mousemove", event => {
                const place = [event.screenX - event.clientX, event.screenY - event.clientY];
                document.documentElement.dataset.place = JSON.stringify(place);
            }, { once: true });
            return [screenX + innerWidth / 2, screenY + outerHeight, innerWidth, innerHeight];
        });
        const point = [Math.round(middle), Math.round(bottom - height / 2)] as const;
        await this.App.Input({ Move: point }, { Move: [point[0] + 1, point[1]] });
        const place = await this.App.Until("the place of the page", () => document.documentElement.dataset.place);
        const reader: IJsonReader<readonly [number, number]> = JSON;
        this.Browser.PlacePage(...reader.parse(place), width, height);
    }
}