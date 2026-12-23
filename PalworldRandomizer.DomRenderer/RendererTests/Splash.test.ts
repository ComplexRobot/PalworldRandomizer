import Assert from "node:assert/strict";
import { test } from "node:test";
import type * as jsdom from "jsdom";
import { CloseSplash, NextFrame } from "../Renderer/Splash.ts";
import { NewWindow } from "./NewWindow.ts";

/** The shared page with its mount element and its splash, which CloseSplash closes once the page is loaded. */
class SplashPage {
    /** The status that the font set of the document tells. */
    public FontStatus: FontFaceSetLoadStatus = "loaded";

    /** Whether the picture of the splash tells that it is loaded. */
    public IsPictureLoaded = true;

    /** The window of the document. */
    private readonly _window: jsdom.DOMWindow;

    /** The mount element of the page. */
    private readonly _mount: HTMLElement;

    /** The splash of the page. */
    private readonly _splash: HTMLElement;

    /** Makes the page with the mount element, which takes no input, and the splash with its picture. */
    public constructor() {
        this._window = NewWindow();
        const document = this._window.document;
        const fonts = Object.defineProperty({}, "status", { get: () => this.FontStatus });
        Object.defineProperty(document, "fonts", { value: fonts });
        this._mount = document.createElement("div");
        this._mount.toggleAttribute("inert", true);
        this._splash = document.createElement("div");
        const picture = document.createElement("img");
        Object.defineProperty(picture, "complete", { get: () => this.IsPictureLoaded });
        this._splash.append(picture);
        document.body.append(this._mount, this._splash);
    }

    /** Closes the splash once the page is loaded. */
    public Close(): Promise<void> {
        return CloseSplash(this._window, this._mount, this._splash);
    }

    /** Whether the splash is closed and the mount element takes input. Throws when only one of the two holds. */
    public IsShown(): boolean {
        const isClosed = this._splash.classList.contains("splash-close");
        Assert.equal(this._mount.hasAttribute("inert"), !isClosed);
        return isClosed;
    }

    /** Settles after the page drew a few frames. Throws when the document itself still loads then. */
    public async DrawFrames(): Promise<void> {
        await NextFrame(this._window);
        await NextFrame(this._window);
        await NextFrame(this._window);
        Assert.equal(this._window.document.readyState, "complete");
    }
}

await test("the splash closes in a later frame of a loaded page, whose UI then takes input", async () => {
    const page = new SplashPage();
    const closed = page.Close();
    Assert.equal(page.IsShown(), false);
    await closed;
    Assert.equal(page.IsShown(), true);
});

await test("the splash stays until the fonts are loaded", async () => {
    const page = new SplashPage();
    page.FontStatus = "loading";
    const closed = page.Close();
    await page.DrawFrames();
    Assert.equal(page.IsShown(), false);
    page.FontStatus = "loaded";
    await closed;
    Assert.equal(page.IsShown(), true);
});

await test("the splash stays until every picture is loaded", async () => {
    const page = new SplashPage();
    page.IsPictureLoaded = false;
    const closed = page.Close();
    await page.DrawFrames();
    Assert.equal(page.IsShown(), false);
    page.IsPictureLoaded = true;
    await closed;
    Assert.equal(page.IsShown(), true);
});