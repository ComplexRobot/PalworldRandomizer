import Assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { AddObserver } from "../Shared/TestObserver.ts";
import { ScrollPlaces } from "./ScrollPlaces.ts";

/** The width of the box, and its first height and that of its content, in CSS pixels. */
const _width = 100;
const _height = 40;
const _contentHeight = 100;

/** A page with a box that scrolls, which jsdom does not lay out, so that the test tells its size. */
class ScrolledPage {
    /** The page. */
    public readonly Page = document.createElement("main");

    /** The box in the page. */
    public readonly Box = document.createElement("div");

    /** The height of the box. */
    private _boxHeight = _height;

    /** The height of what the box holds. */
    private _content = _contentHeight;

    /** How far the box is scrolled down. */
    private _top = 0;

    /** Reports the size to the observer of the page. */
    private readonly _report = AddObserver();

    /** Adds the page to the document. Its box scrolls no further than its content reaches. */
    public constructor() {
        Object.defineProperties(this.Box, {
            clientWidth: { value: _width },
            scrollWidth: { value: _width },
            clientHeight: { get: () => this._boxHeight },
            scrollHeight: { get: () => Math.max(this._content, this._boxHeight) },
            scrollTop: {
                get: () => this._top,
                set: (top: number) => {
                    this._top = Math.min(top, this.Box.scrollHeight - this._boxHeight);
                },
            },
        });
        this.Page.append(this.Box);
        document.body.append(this.Page);
    }

    /** Scrolls the box down to the pixels as the user does. */
    public Scroll(top: number): void {
        this.Box.scrollTop = top;
        this.Box.dispatchEvent(new window.Event("scroll"));
    }

    /** Gives the box the height, whose position the browser then limits, and tells the observer of it. */
    public Resize(height: number): void {
        this._boxHeight = height;
        this.Limit();
        this._report(new DOMRect(0, 0, _width, height));
    }

    /** Gives the box content of the height, for which the browser limits the position. */
    public Fill(contentHeight: number): void {
        this._content = contentHeight;
        this.Limit();
    }

    /** Limits the position to the end of the content, of which the browser tells the page. */
    private Limit(): void {
        this.Scroll(this._top);
    }
}

/** Makes a page whose box the user scrolled to its end, with its place kept. */
function NewPage(): ScrolledPage {
    const page = new ScrolledPage();
    new ScrollPlaces().Keep(page.Page);
    page.Scroll(_contentHeight - _height);
    return page;
}

afterEach(() => {
    document.body.replaceChildren();
});

await test("a box that grows and shrinks back is at the place of the user again", () => {
    const page = NewPage();
    page.Resize(70);
    Assert.equal(page.Box.scrollTop, 30);
    page.Resize(50);
    Assert.equal(page.Box.scrollTop, 50);
    page.Resize(200);
    Assert.equal(page.Box.scrollTop, 0);
    page.Resize(_height);
    Assert.equal(page.Box.scrollTop, 60);
});

await test("a scroll by the user in a larger box takes the place of the position before", () => {
    const page = NewPage();
    page.Resize(70);
    page.Scroll(10);
    page.Resize(_height);
    Assert.equal(page.Box.scrollTop, 10);
});

await test("a late event of the limited position does not count as a scroll by the user", () => {
    const page = NewPage();
    page.Resize(70);
    page.Resize(_height);
    page.Resize(70);
    page.Box.dispatchEvent(new window.Event("scroll"));
    page.Resize(_height);
    Assert.equal(page.Box.scrollTop, 60);
});

await test("content without a name shows from its top, also once the box has its former size again", () => {
    const page = new ScrolledPage();
    const places = new ScrollPlaces();
    places.Keep(page.Page);
    page.Scroll(60);
    page.Resize(70);
    places.ShowContent(page.Box, null);
    page.Resize(_height);
    Assert.equal(page.Box.scrollTop, 0);
    page.Scroll(60);
    page.Fill(80);
    page.Fill(_contentHeight);
    page.Resize(70);
    page.Resize(_height);
    Assert.equal(page.Box.scrollTop, 40);
});

await test("a content with a name shows from its top at first, and then where the user left it", () => {
    const page = new ScrolledPage();
    const places = new ScrollPlaces();
    places.Keep(page.Page);
    const steps = [["first", 0, 60], ["second", 0, 30], ["first", 60, 50], ["second", 30, 30]] as const;

    for (const [name, shown, next] of steps) {
        places.ShowContent(page.Box, name);
        Assert.equal(page.Box.scrollTop, shown);
        page.Scroll(next);
        places.ShowContent(page.Box, name);
        Assert.equal(page.Box.scrollTop, next);
    }
});

await test("a content that comes back shorter shows the nearest place, and keeps that of the user", () => {
    const page = new ScrolledPage();
    const places = new ScrollPlaces();
    places.Keep(page.Page);
    places.ShowContent(page.Box, "first");
    page.Scroll(60);
    const shown = [80, _contentHeight].map(contentHeight => {
        places.ShowContent(page.Box, "second");
        page.Fill(contentHeight);
        places.ShowContent(page.Box, "first");
        return page.Box.scrollTop;
    });
    Assert.deepEqual(shown, [40, 60]);
});

await test("a content that comes back in a larger box is at its place once the box has its former size", () => {
    const page = new ScrolledPage();
    const places = new ScrollPlaces();
    places.Keep(page.Page);
    places.ShowContent(page.Box, "first");
    page.Scroll(60);
    places.ShowContent(page.Box, "second");
    page.Resize(70);
    places.ShowContent(page.Box, "first");
    Assert.equal(page.Box.scrollTop, 30);
    page.Resize(_height);
    Assert.equal(page.Box.scrollTop, 60);
});

await test("a content is at its place in another box, as after another page in the same tab", () => {
    const former = new ScrolledPage();
    const places = new ScrollPlaces();
    places.ShowContent(former.Box, "first");
    const end = places.Keep(former.Page);
    former.Scroll(60);
    end();
    former.Page.remove();
    const page = new ScrolledPage();
    places.ShowContent(page.Box, "first");
    places.Keep(page.Page);
    Assert.equal(page.Box.scrollTop, 60);
});

await test("a box that left the page is forgotten", () => {
    const page = NewPage();
    page.Resize(70);
    page.Box.remove();
    page.Resize(80);
    page.Page.append(page.Box);
    page.Resize(_height);
    Assert.equal(page.Box.scrollTop, 20);
});

await test("a page that comes back finds its box where it was, also after it grew meanwhile", () => {
    const page = new ScrolledPage();
    const places = new ScrollPlaces();
    const end = places.Keep(page.Page);
    page.Scroll(60);
    end();
    page.Resize(70);
    places.Keep(page.Page);
    Assert.equal(page.Box.scrollTop, 30);
    page.Resize(_height);
    Assert.equal(page.Box.scrollTop, 60);
});

await test("a box in a content is where the user left it once the content shows again, also when it grew", () => {
    const page = new ScrolledPage();
    const places = new ScrollPlaces();
    places.Keep(page.Page);
    places.ShowContent(page.Page, "first");
    page.Scroll(20);
    places.ShowContent(page.Page, "second");
    page.Resize(0);
    page.Scroll(0);
    places.ShowContent(page.Page, "first");
    page.Resize(50);
    Assert.equal(page.Box.scrollTop, 20);
});