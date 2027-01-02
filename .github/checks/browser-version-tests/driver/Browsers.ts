import { mkdirSync, mkdtempSync, writeFileSync } from "node:fs";
import Path from "node:path";
import type { Browser, BrowserContext, BrowserContextOptions } from "playwright-core";
import type { BrowserName } from "../../host-questions/BrowserName.ts";
import { LoadPackage } from "../../host-questions/LoadPackage.ts";
import { Within } from "../../host-questions/Within.ts";
import type { IVersionTest } from "./IVersionTest.ts";

/** The settings of a Chromium and of a Firefox that block the storage of every site. */
const _blockingChromium = "{\"profile\":{\"default_content_setting_values\":{\"cookies\":2}}}";
const _blockingFirefox: Readonly<Record<string, number>> = { "network.cookie.cookieBehavior": 2 };

/**
 * Has the small Chromium give each letter its exact width, as a Chromium with a window does. Rounded to whole pixels,
 * the texts take more room than a user sees.
 */
const _chromiumArguments: readonly string[] = ["--font-render-hinting=none"];

/** The name under which Playwright starts the Chrome of the runner. */
const _chrome = "chrome";

/** What tells a page that it runs in the browser of an iPad, which calls itself that of a Mac. */
const _iPadAgent = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 Safari/605.1.15";

/** The browser of a run, which gives each test a new profile. */
export class Browsers {
    /** The driver of the engines. */
    private readonly _playwright = LoadPackage("playwright-core");

    /** The engine. */
    private readonly _engine: BrowserName;

    /** The folder for the profiles that need files. */
    private readonly _folder: string;

    /** The browser of all tests that need no settings of their own, or null while none runs. */
    private _shared: Promise<Browser> | null = null;

    /** Takes the engine and the folder for files. */
    public constructor(engine: BrowserName, folder: string) {
        this._engine = engine;
        this._folder = folder;
    }

    /** Opens a new profile that fits the test. */
    public async Open(test: IVersionTest): Promise<BrowserContext> {
        if (test.BlocksStorage === true) {
            return this.OpenBlocking();
        }

        if (test.KeepsLeftPages === true) {
            // The Chromium of Playwright without a window keeps no page, so this takes the Chrome of the runner.
            return this._playwright.chromium.launchPersistentContext(this.NewProfile(),
                { channel: _chrome, ignoreDefaultArgs: ["--disable-back-forward-cache"] });
        }

        const options: BrowserContextOptions = test.IsIPad === true ? { userAgent: _iPadAgent, hasTouch: true } : {};

        // Only a profile on the disk lets WebKit save the icons in its database, as Safari does.
        return this._engine === "webkit" ? this._playwright.webkit.launchPersistentContext(this.NewProfile(), options)
            : (await this.Shared()).newContext(options);
    }

    /** Ends the browser of all tests, if one runs. */
    public async Close(): Promise<void> {
        const present = this._shared;
        this._shared = null;

        // One that does not end in time ends with this program.
        await Within("the end of the browser", present?.then(browser => browser.close()) ?? Promise.resolve())
            .catch((error: unknown) => {
                console.error(error);
            });
    }

    /** The browser of all tests. Starts another one when none runs, also after one that ended or did not start. */
    private async Shared(): Promise<Browser> {
        const starting = this._shared ?? this.Launch();
        this._shared = starting;

        try {
            return await starting;
        } catch (error: unknown) {
            this.Forget(starting);
            throw error;
        }
    }

    /** Starts the browser of all tests. */
    private async Launch(): Promise<Browser> {
        const browser = await this._playwright[this._engine]
            .launch({ args: this._engine === "chromium" ? [..._chromiumArguments] : [] });
        const present = this._shared;
        browser.once("disconnected", () => {
            this.Forget(present);
        });
        return browser;
    }

    /** Has the next test start another browser, unless one started since. */
    private Forget(ended: Promise<Browser> | null): void {
        if (this._shared === ended) {
            this._shared = null;
        }
    }

    /** Makes the folder of a new profile. */
    private NewProfile(): string {
        mkdirSync(this._folder, { recursive: true });
        return mkdtempSync(Path.join(this._folder, "profile-"));
    }

    /**
     * Opens a browser of its own that blocks the storage. The Chromium of Playwright without a window does not read
     * that setting, so this takes the Chrome of the runner.
     */
    private async OpenBlocking(): Promise<BrowserContext> {
        const profile = this.NewProfile();

        if (this._engine === "firefox") {
            return this._playwright.firefox.launchPersistentContext(profile,
                { firefoxUserPrefs: { ..._blockingFirefox } });
        }

        const settings = Path.join(profile, "Default");
        mkdirSync(settings);
        writeFileSync(Path.join(settings, "Preferences"), _blockingChromium);
        return this._playwright.chromium.launchPersistentContext(profile, { channel: _chrome });
    }
}