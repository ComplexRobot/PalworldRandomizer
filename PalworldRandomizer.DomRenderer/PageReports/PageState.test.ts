import Assert from "node:assert/strict";
import { test } from "node:test";
import type * as jsdom from "jsdom";
import { NewWindow } from "../RendererTests/NewWindow.ts";
import { PageState } from "./PageState.ts";

/** The place that every element of the tests has, which jsdom does not lay out. */
const _box: Readonly<Pick<DOMRect, "left" | "top" | "width" | "height">> =
    { left: 10, top: 20.4, width: 34, height: 26 };

/** A page whose elements all have one place, with what its state asks of the browser. */
class ReadPage {
    /** The window of the page. */
    public readonly Window: jsdom.DOMWindow;

    /** Whether the state drew a frame or read a place, in their order. */
    public readonly Reads: ("frame" | "place")[] = [];

    /** The element on top at the place. */
    public Top: Element | null = null;

    /** The state of the page. */
    public readonly State: PageState;

    /** Makes the page. Gives it what jsdom lacks: places, checkVisibility by the attribute hidden and a top element. */
    public constructor() {
        this.Window = NewWindow();
        const reads = this.Reads;
        Object.defineProperties(this.Window.Element.prototype, {
            checkVisibility: {
                /** Whether neither the element nor one around it is hidden. */
                value(this: Element): boolean {
                    return this.closest("[hidden]") === null;
                },
            },
            getBoundingClientRect: {
                /** Notes the read and gives the place. */
                value(): typeof _box {
                    reads.push("place");
                    return _box;
                },
            },
        });
        Object.defineProperty(this.Window.document, "elementFromPoint", { value: () => this.Top });
        this.State = new PageState(this.Window.document);
    }

    /** Adds an element of the tag with the text and the attributes to the page. */
    public Add(tag: string, text: string, attributes: Readonly<Record<string, string>> = {}): Element {
        const element = this.Window.document.createElement(tag);
        element.textContent = text;
        Object.entries(attributes).forEach(([name, value]) => {
            element.setAttribute(name, value);
        });
        this.Window.document.body.append(element);
        return element;
    }

    /** Raises a plain event of the type on the body. */
    public Raise(type: string): void {
        this.Window.document.body.dispatchEvent(new this.Window.Event(type, { bubbles: true }));
    }

    /** Has the browser draw no frame, or notes each frame that the state counts. */
    public Draw(hasFrames: boolean): void {
        const draw = this.Window.requestAnimationFrame.bind(this.Window);
        this.Window.requestAnimationFrame = callback => hasFrames
            ? draw(time => {
                this.Reads.push("frame");
                callback(time);
            })
            : 0;
    }
}

await test("the state names each control that the page hides or shows, and the place of those that show", async () => {
    const page = new ReadPage();
    page.Top = page.Add("button", "Hide\n    Categories");
    page.Add("div", "", { role: "separator", "aria-label": "Border" });
    page.Add("button", "Gone", { hidden: "" });
    page.Add("span", "no control");
    page.Add("div", "no control either", { role: "presentation" });
    page.Top.setAttribute("aria-hidden", "true");
    const lines = (await page.State.Read()).split("\n");
    Assert.equal(lines[3], "The page hides 1 elements: button 'Gone'");
    Assert.match(lines[4] ?? "", /^The page shows 2 elements in its window of \d+x\d+:$/);
    Assert.deepEqual(lines.slice(5), [
        "button 'Hide Categories' at 10,20 size 34x26, kept out of the list of controls",
        "separator 'Border' at 10,20 size 34x26, covered or outside the window",
    ]);
});

await test("the state counts the frames before it reads a place, and tells of a browser that draws none", async () => {
    const page = new ReadPage();
    page.Add("button", "New tab");
    page.Draw(true);
    Assert.match(await page.State.Read(), /^The browser drew [1-9]\d* frames of the page in 1\.\d seconds\.\n/);
    Assert.ok(page.Reads.lastIndexOf("frame") < page.Reads.indexOf("place"));
    page.Draw(false);
    Assert.match(await page.State.Read(), /^The browser drew 0 frames of the page in 1\.\d seconds\.\n/);
});

await test("the state tells whether the last press of the mouse ended, also when the page stops it", async () => {
    const page = new ReadPage();
    page.Window.document.addEventListener("pointerup", event => {
        event.stopImmediatePropagation();
    }, true);
    page.Raise("pointerup");
    Assert.match(await page.State.Read(), /\nThe page got no press of the mouse\.\n/);
    page.Raise("pointerdown");
    Assert.match(await page.State.Read(), /press of the mouse 1\.\d seconds ago and no release after it\.\n/);
    page.Raise("pointerup");
    Assert.match(await page.State.Read(), /the mouse 2\.\d seconds ago, and its release 1\.\d seconds ago\.\n/);
    page.Raise("pointerdown");
    page.Raise("pointercancel");
    Assert.match(await page.State.Read(), /ago, and the browser canceled it 1\.\d seconds ago\.\n/);
});