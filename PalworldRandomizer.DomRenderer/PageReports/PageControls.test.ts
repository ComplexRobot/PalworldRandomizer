import Assert from "node:assert/strict";
import { test } from "node:test";
import type * as jsdom from "jsdom";
import { Jsdom } from "../Notices/Jsdom.ts";
import type { IControlState } from "./IControlState.ts";
import { PageControls } from "./PageControls.ts";

/** The name of the control that the tests read. */
const _name = "Human Rarity";

/** The place of every element of the tests, which jsdom does not lay out. */
const _box: Readonly<Pick<DOMRect, "left" | "top" | "width" | "height">> = { left: 10, top: 20, width: 40, height: 30 };

/** A page with one control of the name between others. */
class ControlPage {
    /** The window of the page. */
    public readonly Window: jsdom.DOMWindow;

    /** The element on top at the points that lie above the height, and nothing below it. */
    public Covered = Infinity;

    /** Makes the page. Gives its elements a place and checkVisibility, which jsdom lacks, by the attribute hidden. */
    public constructor(html: string) {
        const jsdomModule = Jsdom();
        this.Window = new jsdomModule.JSDOM(html, { pretendToBeVisual: true }).window;
        const document = this.Window.document;
        Object.defineProperties(this.Window.Element.prototype, {
            checkVisibility: {
                /** Whether neither the element nor one around it is hidden. */
                value(this: Element): boolean {
                    return this.closest("[hidden]") === null;
                },
            },
            getBoundingClientRect: { value: () => _box },
        });
        Object.defineProperty(document, "elementFromPoint", {
            value: (across: number, down: number) =>
                across > _box.left && down < this.Covered ? this.Control() : document.body,
        });
    }

    /** The control of the name that shows. */
    public Control(): HTMLInputElement | null {
        return this.Window.document.querySelector<HTMLInputElement>(`:not([hidden]) > [aria-label="${_name}"]`);
    }

    /** The state of the control of the name. */
    public State(): IControlState {
        return new PageControls(this.Window.document).StateOf(_name);
    }
}

await test("the value of each kind of control is read in words", () => {
    const values = [
        `<input type="text" aria-label="${_name}" value="4">`,
        `<input type="checkbox" role="switch" aria-label="${_name}" checked>`,
        `<input type="radio" aria-label="${_name}">`,
        `<select aria-label="${_name}"><option value="a">Scale All</option><option value="b" selected>Full</option>`
        + "</select>",
    ].map(html => new ControlPage(html).State().Value);
    Assert.deepEqual(values, ["4", "On", "Off", "Full"]);
});

await test("a button goes by its text, and has no value", () => {
    const page = new ControlPage(`<button type="button">${_name}</button><button type="button">Other</button>`);
    const state = page.State();
    Assert.equal(state.Count, 1);
    Assert.equal(state.Value, "");
});

await test("the state names the place, the focus and the selected text, and whether the control is disabled", () => {
    const page = new ControlPage(`<input type="text" aria-label="Other"><input type="text" aria-label="${_name}"
        value="25">`);
    const { Left: left, Top: top, Width: width, Height: height, ...rest } = page.State();
    Assert.deepEqual([left, top, width, height], [_box.left, _box.top, _box.width, _box.height]);
    Assert.deepEqual(rest, {
        Count: 1, Value: "25", Selected: "", Disabled: false, Focused: false, Reachable: true, PageWidth: 0,
    });
    page.Control()?.focus();
    page.Control()?.select();
    Assert.equal(page.State().Focused, true);
    Assert.equal(page.State().Selected, "25");
    page.Control()?.toggleAttribute("disabled", true);
    Assert.equal(page.State().Disabled, true);
});

await test("a control that another element covers in part is out of reach", () => {
    const page = new ControlPage(`<input type="text" aria-label="${_name}">`);
    page.Covered = _box.top + (_box.height / 2) + 1;
    Assert.equal(page.State().Reachable, false);
});

await test("the state tells how many controls of the name show, and leaves hidden ones and other elements out", () => {
    const control = `<input type="text" aria-label="${_name}" value="4">`;
    const page = new ControlPage(`<div hidden>${control}</div><p aria-label="${_name}"></p><div>${control}</div>`);
    Assert.equal(page.State().Count, 1);
    Assert.equal(page.State().Value, "4");
    ([[control + control, 2], ["", 0]] as const).forEach(([html, count]) => {
        const state = new ControlPage(html).State();
        Assert.equal(state.Count, count);
        Assert.equal(state.Value, "");
        Assert.equal(state.Reachable, false);
    });
});