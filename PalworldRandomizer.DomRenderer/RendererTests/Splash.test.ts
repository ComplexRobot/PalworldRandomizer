import Assert from "node:assert/strict";
import { test } from "node:test";
import type * as jsdom from "jsdom";
import { CloseSplash, NextFrame, WatchFiles } from "../Renderer/Splash.ts";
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
        picture.setAttribute("src", "Assets/Pictures/Icon.ico");
        Object.defineProperty(picture, "complete", { get: () => this.IsPictureLoaded });
        this._splash.append(picture);
        document.body.append(this._mount, this._splash);
    }

    /** Adds an element with the attributes to the page, as a browser extension does, and returns it. */
    public Add(tag: "img" | "link", attributes: readonly (readonly [string, string])[]): HTMLElement {
        const element = this._window.document.createElement(tag);
        attributes.forEach(([name, value]) => {
            element.setAttribute(name, value);
        });
        this._window.document.body.append(element);
        return element;
    }

    /** Adds a link to the file, which does not load, to the page with the watch of its files. */
    public FailLink(rel: "preload" | "stylesheet", address: string): void {
        WatchFiles(this._window);
        this.Add("link", [["rel", rel], ["href", address]]).dispatchEvent(new this._window.Event("error"));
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

/** Tests that the splash closes although the page also holds an element whose file, from elsewhere, does not load. */
async function TestForeignFile(...element: Parameters<SplashPage["Add"]>): Promise<void> {
    const page = new SplashPage();
    const added = page.Add(...element);
    const closed = page.Close();

    try {
        await page.DrawFrames();
        Assert.equal(page.IsShown(), true);
    } finally {
        added.remove();
        await closed;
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

await test("a style sheet of the app that does not load keeps the splash, and the error names it", async () => {
    const page = new SplashPage();
    page.FailLink("stylesheet", "Assets/UI/UI.css");
    await Assert.rejects(page.Close(), /UI\.css/);
    Assert.equal(page.IsShown(), false);
});

await test("a font of the app that does not load does not keep the splash", async () => {
    const page = new SplashPage();
    page.FailLink("preload", "Assets/Fonts/FluentSystemIcons-Regular.ttf");
    await page.Close();
    Assert.equal(page.IsShown(), true);
});

await test("a style sheet of a browser extension does not keep the splash", async () => {
    const page = new SplashPage();
    page.FailLink("stylesheet", "https://extension.test/content.css");
    await page.Close();
    Assert.equal(page.IsShown(), true);
});

await test("a picture of a browser extension does not keep the splash", async () => {
    await TestForeignFile("img", [["src", "https://extension.test/picture.png"]]);
});