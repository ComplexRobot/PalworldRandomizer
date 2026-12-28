import Assert from "node:assert/strict";
import { test } from "node:test";
import type * as jsdom from "jsdom";
import { NewWindow } from "../RendererTests/NewWindow.ts";
import { ContentsOrders } from "./ContentsOrders.ts";
import type { IContentsState } from "./IContentsState.ts";
import { PageContents } from "./PageContents.ts";

/** The name of the contents, and the selector of the element that gets them, which is the name of its tag. */
const _name = "Text box";
const _selector = "main";

/** The text that the test types into the text box, and the word of it that it selects. */
const _typedWords = "one two";
const _selectedWord = "two";

/** How far the test scrolls the box to the right and down, in CSS pixels. */
const _right = 10;
const _down = 20;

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

    /** Each order about the app, as its number, its name and the text that it saves, or null when it only reads. */
    public readonly AppOrders: (readonly [number, string, string | null])[] = [];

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
        const hidden = document.createElement(_selector);
        hidden.hidden = true;
        document.body.append(document.createElement(_selector), hidden);
        this._orders = new ContentsOrders(new PageContents(document), (order, state) => {
            this._answers.push([order, state]);
        }, order => {
            this.StateOrders.push(order);
        }, {
            /** Notes the order. */
            TellControl: (order, name) => {
                this.AppOrders.push([order, name, null]);
            },

            /** Notes the order. */
            SaveText: (order, name, text) => {
                this.AppOrders.push([order, name, text]);
            },
        });
    }

    /** The number of each order that the page answered so far, with the state in its answer. */
    public Answers(): readonly (readonly [number, IContentsState])[] {
        return this._answers;
    }

    /** Orders the page to put new contents into the element that the selector gives. */
    public OrderPut(number: number, selector = _selector, grows = false): void {
        this.Take({ Number: number, Kind: "Put", Name: _name, Selector: selector, Grows: grows });
    }

    /** Orders the page to tell the state of the contents of the name. */
    public OrderRead(number: number, name = _name): void {
        this.Take({ Number: number, Kind: "Read", Name: name });
    }

    /** Orders the page to tell its own state. */
    public OrderState(number: number): void {
        this.Take({ Number: number, Kind: "State" });
    }

    /** Gives the page the value as JSON in the place of an order. */
    public Take(value: unknown): void {
        this._orders.CarryOut(JSON.stringify(value));
    }

    /** Gives the page no order. */
    public TakeNone(): void {
        this._orders.CarryOut("");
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
    const place = page.Window.document.querySelector(_selector);
    Assert.ok(place);
    place.append("Text of the app");
    page.OrderPut(1);
    const textBox = page.TextBox();
    const box = textBox.parentElement;
    Assert.ok(box);
    Assert.ok(place.firstChild === box);
    textBox.value = _typedWords;
    textBox.focus();
    textBox.setSelectionRange(_typedWords.length - _selectedWord.length, _typedWords.length);
    box.scrollLeft = _right;
    box.scrollTop = _down;
    page.OrderRead(2);
    place.hidden = true;
    page.OrderRead(3);
    place.hidden = false;
    place.style.visibility = "hidden";
    page.OrderRead(4);
    const used = {
        ..._newState, Text: _typedWords, Selected: _selectedWord, Right: _right, Down: _down, Focused: _name,
    };
    const hidden = { ...used, Shown: false };
    Assert.deepEqual(page.Answers(), [[1, _newState], [2, used], [3, hidden], [4, hidden]]);
});

await test("the box of contents keeps its height, or has none of its own when it grows", () => {
    const heights = [false, true].map(grows => {
        const page = new OrderedPage();
        page.OrderPut(1, _selector, grows);
        return page.TextBox().parentElement?.style.height;
    });
    Assert.deepEqual(heights, ["120px", ""]);
});

await test("the page carries out an order once, however often the server gives it", () => {
    const page = new OrderedPage();
    page.OrderPut(5);
    page.OrderPut(5);
    page.TakeNone();
    Assert.deepEqual(page.Answers(), [[5, _newState]]);
    Assert.equal(page.Window.document.querySelectorAll("input").length, 1);
});

await test("an order fails without an answer when no or more than one place shows or no contents have the name", () => {
    const page = new OrderedPage();
    page.Window.document.body.append(page.Window.document.createElement("p"), page.Window.document.createElement("p"));
    Assert.throws(() => {
        page.OrderPut(1, "[hidden]");
    }, /shows 0 elements for \[hidden\], not one/);
    Assert.throws(() => {
        page.OrderPut(2, "p");
    }, /shows 2 elements for p, not one/);
    Assert.throws(() => {
        page.OrderRead(3, "Other");
    }, /put no contents Other into the page/);
    Assert.deepEqual(page.Answers(), []);
});

await test("an order for the state of the page asks for it once and changes no contents", () => {
    const page = new OrderedPage();
    page.OrderState(1);
    page.OrderState(1);
    Assert.deepEqual(page.StateOrders, [1]);
    Assert.deepEqual(page.Answers(), []);
});

await test("an order about the app goes to the app once and changes no contents", () => {
    const page = new OrderedPage();
    page.Take({ Number: 1, Kind: "Control", Name: _name });
    page.Take({ Number: 1, Kind: "Control", Name: _name });
    page.Take({ Number: 2, Kind: "Save", Name: _name, Text: _typedWords });
    Assert.deepEqual(page.AppOrders, [[1, _name, null], [2, _name, _typedWords]]);
    Assert.deepEqual(page.Answers(), []);
});

await test("a text that is no order fails", () => {
    const page = new OrderedPage();
    const orders = [
        null,
        [],
        { Number: 1 },
        { Kind: "State" },
        { Number: 1, Kind: "Other", Name: _name },
        { Number: 1, Kind: "Read" },
        { Number: 1, Kind: "Save", Name: _name },
        { Number: 1, Kind: "Put", Name: _name, Selector: _selector },
    ];
    orders.forEach(order => {
        Assert.throws(() => {
            page.Take(order);
        }, /a text that is no order/);
    });
    page.OrderPut(1);
    Assert.deepEqual(page.Answers(), [[1, _newState]]);
});