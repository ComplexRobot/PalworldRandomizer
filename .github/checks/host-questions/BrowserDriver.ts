import Path from "node:path";
import type { BrowserContext } from "playwright-core";
import { ErrorText } from "../../../PalworldRandomizer.DomRenderer/Renderer/ErrorText.ts";
import type { MadeUpSystem } from "../made-up-host/MadeUpSystem.ts";
import type { BrowserName } from "./BrowserName.ts";
import { BundleQuestions } from "./BundleQuestions.ts";
import type { IHostDriver } from "./IHostDriver.ts";
import type { IQuestionStart } from "./IQuestionStart.ts";
import type { IStartOutcome } from "./IStartOutcome.ts";
import { LoadPackage } from "./LoadPackage.ts";
import { PageVisit } from "./PageVisit.ts";
import { BrowserPageFolder, WorkFolder } from "./Paths.ts";
import { PublishedPage } from "./PublishedPage.ts";
import type { QuestionFiles } from "./QuestionFiles.ts";
import { RemoveFolder } from "./RemoveFolder.ts";
import type { Situation } from "./Situation.ts";
import { Within } from "./Within.ts";

/** The milliseconds in which a browser starts. */
const _startLimit = 30_000;

/** The folder of the profile, which the browser keeps from one visit to the next. */
const _profile = Path.join(WorkFolder, "profile");

/** Where the host of the browser runs. */
export function BrowserSystem(name: BrowserName): MadeUpSystem {
    switch (name) {
        case "chromium":
            return "Chromium";
        case "firefox":
            return "Firefox";
        case "webkit":
            return "Safari";
    }
}

/** Ends the browser. Tells what kept it from its end. */
async function EndProblems(browser: BrowserContext): Promise<readonly string[]> {
    return Within("the end of the browser", browser.close()).then(() => [], (error: unknown) => [ErrorText(error)]);
}

/** Opens the published browser version in one browser. */
export class BrowserDriver implements IHostDriver {
    /** The name of the browser. */
    private readonly _name: BrowserName;

    /** The server of the page. */
    private readonly _server: PublishedPage;

    /** The address of the page. */
    private readonly _address: string;

    /** The files of the questions. */
    private readonly _files: QuestionFiles;

    /** Takes the name of the browser, the server with the address of its page, and the files of the questions. */
    private constructor(name: BrowserName, server: PublishedPage, address: string, files: QuestionFiles) {
        this._name = name;
        this._server = server;
        this._address = address;
        this._files = files;
    }

    /** Starts the server. The browser version has to be published before. */
    public static async Start(name: BrowserName, files: QuestionFiles): Promise<BrowserDriver> {
        const server = new PublishedPage(BrowserPageFolder, BundleQuestions(null, Path.join(WorkFolder, "scripts")));
        return new BrowserDriver(name, server, await server.Start(), files);
    }

    /**
     * Opens the page in a new profile, for the usual start after a visit before, and settles once the browser ended.
     * The log holds the entries of both visits.
     */
    public async Ask(situation: Situation): Promise<IStartOutcome> {
        this._files.Restore();
        RemoveFolder(_profile);

        if (situation !== "Usual") {
            return this.Visit(situation);
        }

        const before = await this.Visit("VisitBefore");

        if (before.Broken !== null || before.Late.length > 0) {
            return { ...before, Broken: `The visit before failed. ${before.Broken ?? "It had all of its files."}` };
        }

        const usual = await this.Visit(situation);
        return { ...usual, Starts: before.Starts + usual.Starts };
    }

    /** Ends the server. */
    public End(): void {
        this._server.Stop();
    }

    /** Starts the browser with the profile, opens the page and ends the browser, as the user does for each visit. */
    private async Visit(situation: IQuestionStart["Situation"]): Promise<IStartOutcome> {
        this._server.Serve(situation === "VisitBefore" ? "Usual" : situation);
        // The small Chromium without a window gives a page each permission, so this is the whole one.
        const browser = await LoadPackage("playwright-core")[this._name].launchPersistentContext(_profile,
            { timeout: _startLimit, ...this._name === "chromium" ? { channel: "chromium" } : {} });
        const start = { System: BrowserSystem(this._name), Situation: situation, Folder: "" };

        try {
            const page = await Within("a new page", browser.newPage());
            const outcome = await new PageVisit(page, start, this._files).Run(this._address);
            return { ...outcome, Late: [...outcome.Late, ...await EndProblems(browser)] };
        } catch (error: unknown) {
            throw new Error([ErrorText(error), ...await EndProblems(browser)].join("\n"));
        }
    }
}