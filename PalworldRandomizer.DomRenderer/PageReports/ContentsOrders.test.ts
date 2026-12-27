import Assert from "node:assert/strict";
import { test } from "node:test";
import type * as jsdom from "jsdom";
import { NewWindow } from "../RendererTests/NewWindow.ts";
import { ContentsOrders } from "./ContentsOrders.ts";
import type { IContentsState } from "./IContentsState.ts";
import { PageContents } from "./PageContents.ts";

/** The name of the contents, and the selector of the place that gets them. */
const _name = "Text box";
const _place = "main";

/** The state of new contents that show, in a page whose body has the focus. */
const _newState: IContentsState = { Shown: true, Text: "", Selected: "", Right: 0, Down: 0, Focused: "body" };

/** A page with a place for contents and a hidden one, which carries out orders and keeps the answers. */
class OrderedPage {
    /** The window of the page. */
    public readonly Window: jsdom.DOMWindow;

    /** The number of each order that the page answered, with the state in its answer. */
    private readonly _answers: (readonly [number, IContentsState])[] = [];

    /** The number of each order to tell the state of the page. */
    public readonly StateOrders: number[] = [];

    /** Carries out the orders. */
    private readonly _orders: ContentsOrders;

    /** Makes the page. Gives its elements checkVisibility, which jsdom lacks, by the attributes hidden and style. */
    public constructor() {
        this.Window = NewWindow();
        const document = this.Window.document;
        Object.defineProperty(this.Window.Element.prototype, "checkVisibility", {
            /** Whether neither the element nor one around it is hidden, by its style only if the options ask for it. */
            value(this: Element, options: CheckVisibilityOptions): boolean {
                const selector = options.visibilityProperty === true ? "[hidden], [style*=hidden]" : "[hidden]";
                return this.closest(selector) === null;
            },
        });
        const hidden = document.createElement(_place);
        hidden.hidden = true;
        document.body.append(document.createElement(_place), hidden);
        this._orders = new ContentsOrders(new PageContents(document), (order, state) => {
            this._answers.push([order, state]);
        }, order => {
            this.StateOrders.push(order);
        });
    }

    /** The number of each order that the page answered so far, with the state in its answer. */
    public Answers(): readonly (readonly [number, IContentsState])[] {
        return this._answers;
    }

    /** Gives the page the order. */
    public Order(number: number, place: string | null = null, name: string | null = _name, grows = false): void {
        this._orders.CarryOut(JSON.stringify({ Number: number, Name: name, Place: place, Grows: grows }));
    }

    /** Gives the page the text in the place of an order. */
    public Take(text: string): void {
        this._orders.CarryOut(text);
    }

    /** The text box of the contents. */
    public TextBox(): HTMLInputElement {
        const textBox = this.Window.document.querySelector("input");
        Assert.ok(textBox);
        return textBox;
    }
}

await test("contents come to the start of the place that shows, and the page tells their state", () => {
    const page = new OrderedPage();
    const place = page.Window.document.querySelector(_place);
    Assert.ok(place);
    place.append("Text of the app");
    page.Order(1, _place);
    const textBox = page.TextBox();
    const box = textBox.parentElement;
    Assert.ok(box);
    Assert.ok(place.firstChild === box);
    textBox.value = "one two";
    textBox.focus();
    textBox.setSelectionRange(4, 7);
    box.scrollLeft = 10;
    box.scrollTop = 20;
    page.Order(2);
    place.hidden = true;
    page.Order(3);
    place.hidden = false;
    place.style.visibility = "hidden";
    page.Order(4);
    const used = { ..._newState, Text: "one two", Selected: "two", Right: 10, Down: 20, Focused: _name };
    const hidden = { ...used, Shown: false };
    Assert.deepEqual(page.Answers(), [[1, _newState], [2, used], [3, hidden], [4, hidden]]);
});

await test("the box of contents keeps its height, or has none of its own when it grows", () => {
    const heights = [false, true].map(grows => {
        const page = new OrderedPage();
        page.Order(1, _place, _name, grows);
        return page.TextBox().parentElement?.style.height;
    });
    Assert.deepEqual(heights, ["120px", ""]);
});

await test("the page carries out an order once, however often the server gives it", () => {
    const page = new OrderedPage();
    page.Order(5, _place);
    page.Order(5, _place);
    page.Take("");
    Assert.deepEqual(page.Answers(), [[5, _newState]]);
    Assert.equal(page.Window.document.querySelectorAll("input").length, 1);
});

await test("an order fails without an answer when no or more than one place shows or no contents have the name", () => {
    const page = new OrderedPage();
    page.Window.document.body.append(page.Window.document.createElement("p"), page.Window.document.createElement("p"));
    Assert.throws(() => {
        page.Order(1, "[hidden]");
    }, /shows 0 elements for \[hidden\], not one/);
    Assert.throws(() => {
        page.Order(2, "p");
    }, /shows 2 elements for p, not one/);
    Assert.throws(() => {
        page.Order(3, null, "Other");
    }, /put no contents Other into the page/);
    Assert.deepEqual(page.Answers(), []);
});

await test("an order without a name asks once for the state of the page and changes no contents", () => {
    const page = new OrderedPage();
    page.Order(1, null, null);
    page.Order(1, null, null);
    Assert.deepEqual(page.StateOrders, [1]);
    Assert.deepEqual(page.Answers(), []);
});

await test("a text that is no order fails", () => {
    const page = new OrderedPage();
    [null, [], { Number: 1, Name: _name }, { Number: 1, Name: _name, Place: null }].forEach(order => {
        Assert.throws(() => {
            page.Take(JSON.stringify(order));
        }, /a text that is no order/);
    });
});