import { createRequire } from "node:module";
import Path from "node:path";
import type * as playwrightCore from "playwright-core";
import type { MadeUpSystem } from "../made-up-host/MadeUpSystem.ts";
import type { BrowserName } from "./BrowserName.ts";
import { BundleQuestions } from "./BundleQuestions.ts";
import type { IHostDriver } from "./IHostDriver.ts";
import type { IQuestionStart } from "./IQuestionStart.ts";
import type { IStartOutcome } from "./IStartOutcome.ts";
import type { IVisitOutcome } from "./IVisitOutcome.ts";
import { PageVisit } from "./PageVisit.ts";
import { BrowserPageFolder, QuestionFolderPath, RendererFolder } from "./Paths.ts";
import { PublishedPage } from "./PublishedPage.ts";
import type { QuestionFiles } from "./QuestionFiles.ts";
import { RemoveFolder } from "./RemoveFolder.ts";
import type { Situation } from "./Situation.ts";

/** The folder of the profile, which the browser keeps from one visit to the next. */
const _profile = Path.join(QuestionFolderPath, "profile");

/** Loads the driver of the browsers from the packages of the renderer, whose lock file holds its version. */
function LoadPlaywright(): typeof playwrightCore {
    const load: (name: "playwright-core") => typeof playwrightCore =
        createRequire(Path.join(RendererFolder, "package.json"));
    return load("playwright-core");
}

/** Where the host of the browser runs. */
function SystemOf(name: BrowserName): MadeUpSystem {
    switch (name) {
        case "chromium":
            return "Chromium";
        case "firefox":
            return "Firefox";
        case "webkit":
            return "Safari";
    }
}

/** Opens the published browser version in one browser. */
export class BrowserDriver implements IHostDriver {
    /** Where the host runs. */
    public readonly System: MadeUpSystem;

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
        this.System = SystemOf(name);
        this._name = name;
        this._server = server;
        this._address = address;
        this._files = files;
    }

    /** Starts the server. The browser version has to be published before. */
    public static async Start(name: BrowserName, files: QuestionFiles): Promise<BrowserDriver> {
        const server = new PublishedPage(BrowserPageFolder,
            BundleQuestions(null, Path.join(QuestionFolderPath, "scripts")));
        return new BrowserDriver(name, server, await server.Start(), files);
    }

    /**
     * Opens the page in a new profile, for the usual start after a visit before, and settles once the browser ended.
     * The log holds the entries of both visits.
     */
    public async Ask(situation: Situation): Promise<IStartOutcome> {
        this._files.Restore();
        RemoveFolder(_profile);
        this._server.Situation = "Usual";
        const before = situation === "Usual" ? await this.Visit("VisitBefore") : null;
        this._server.Situation = situation;
        const { Last: last, Late: late, Entries: entries } = await this.Visit(situation);
        const problem = typeof before?.Last === "string" ? [`The visit before broke off: ${before.Last}`] : [];
        return {
            Report: typeof last === "string" ? last
                : last.Kind === "Answers" ? last : `The page ended with ${last.Kind} and no answers.`,
            Late: [...problem, ...before?.Late ?? [], ...late], Entries: entries,
        };
    }

    /** Ends the server. */
    public End(): Promise<void> {
        this._server.Stop();
        return Promise.resolve();
    }

    /** Starts the browser with the profile, opens the page and ends the browser, as the user does for each visit. */
    private async Visit(situation: IQuestionStart["Situation"]): Promise<IVisitOutcome> {
        // The small Chromium without a window gives a page each permission, so this is the whole one.
        const browser = await LoadPlaywright()[this._name].launchPersistentContext(_profile,
            this._name === "chromium" ? { channel: "chromium" } : {});
        const start = { System: this.System, Situation: situation, Folder: "" };

        try {
            return await new PageVisit(await browser.newPage(), start, this._files).Run(this._address);
        } finally {
            await browser.close();
        }
    }
}