import Assert from "node:assert/strict";
import type * as jsdom from "jsdom";
import { NewWindow } from "./NewWindow.ts";
import { Page } from "./TestPage.ts";

/** The selector of the strip. */
const _stripSelector = "[data-shape=Strip]";

/** The selector of the list of the entries in the strip, between its two ends. */
export const EntryListSelector = `${_stripSelector} > :nth-child(2)`;

/**
 * A window that shows the tab strip 9, whose entries are 7 and 8 with the texts 4 and 5 and whose selected entry is 7.
 * The text 1 leads the strip, the button 3, which shows the text 2, trails it, and the text 6 is made for a third entry
 * and not shown.
 */
const _stripWindow = [
    { Kind: "MakeText", Node: 1, Role: "Plain" },
    { Kind: "MakeText", Node: 2, Role: "Plain" },
    { Kind: "MakeButton", Node: 3, Role: "FlatButton", Content: 2, ActivatesOnPress: false },
    { Kind: "MakeText", Node: 4, Role: "Plain" },
    { Kind: "MakeText", Node: 5, Role: "Plain" },
    { Kind: "MakeText", Node: 6, Role: "Plain" },
    { Kind: "MakeStripEntry", Node: 7, Content: 4 },
    { Kind: "MakeStripEntry", Node: 8, Content: 5 },
    { Kind: "MakeStrip", Node: 9, Leading: 1, Trailing: 3 },
    { Kind: "SetEntries", Node: 9, Entries: [7, 8] },
    { Kind: "SetSelected", Node: 7, Selected: true },
    { Kind: "MakeWindow", Node: 10, Content: 9 },
] as const;

/** How far the number of the entry of a tab lies above that of the first node of the tab. */
export const EntryOffset = 6;

/**
 * The operations that make a tab with the title and its close button beside it, as presentation draws them, with new
 * nodes from the first up, the entry of the tab last.
 */
export function MakeTab(first: number, title: string): readonly unknown[] {
    const text = first + 1;
    const tab = first + 2;
    const cross = first + 3;
    const close = first + 4;
    const row = first + 5;
    return [
        { Kind: "MakeSymbol", Node: first, Role: "Plain" },
        { Kind: "SetCharacter", Node: first, Character: "\uE0A1" },
        { Kind: "MakeText", Node: text, Role: "Plain" },
        { Kind: "SetText", Node: text, Text: title },
        { Kind: "MakeContainer", Node: tab, Role: "Tab", Direction: "Horizontal", Scrolls: false },
        { Kind: "SetChildren", Node: tab, Children: [{ Node: first, Fills: false }, { Node: text, Fills: false }] },
        { Kind: "MakeSymbol", Node: cross, Role: "SmallSymbol" },
        { Kind: "SetCharacter", Node: cross, Character: "\uE0A2" },
        { Kind: "MakeButton", Node: close, Role: "SmallFlatButton", Content: cross, ActivatesOnPress: true },
        { Kind: "SetAccessibleName", Node: close, Name: "Close tab" },
        { Kind: "MakeContainer", Node: row, Role: "Plain", Direction: "Horizontal", Scrolls: false },
        { Kind: "SetChildren", Node: row, Children: [{ Node: tab, Fills: false }, { Node: close, Fills: false }] },
        { Kind: "MakeStripEntry", Node: first + EntryOffset, Content: row },
    ];
}

/**
 * A window that shows the tab strip 23 with the tabs Map and Pals, whose entries are 7 and 14, and the plus, whose
 * symbol is 15 and whose entry is 16. The Undo item with the entry 20 is made and not shown. The tab Map is selected.
 */
export const TabsWindow = [
    ...MakeTab(1, "Map"),
    ...MakeTab(8, "Pals"),
    { Kind: "MakeSymbol", Node: 15, Role: "StripButton" },
    { Kind: "SetCharacter", Node: 15, Character: "\uE0A3" },
    { Kind: "SetAccessibleName", Node: 15, Name: "New tab" },
    { Kind: "MakeStripEntry", Node: 16, Content: 15 },
    { Kind: "MakeSymbol", Node: 17, Role: "Plain" },
    { Kind: "SetCharacter", Node: 17, Character: "\uE0A4" },
    { Kind: "MakeText", Node: 18, Role: "Plain" },
    { Kind: "SetText", Node: 18, Text: "Undo" },
    { Kind: "MakeContainer", Node: 19, Role: "StripButton", Direction: "Horizontal", Scrolls: false },
    { Kind: "SetChildren", Node: 19, Children: [{ Node: 17, Fills: false }, { Node: 18, Fills: false }] },
    { Kind: "MakeStripEntry", Node: 20, Content: 19 },
    { Kind: "MakeText", Node: 21, Role: "Plain" },
    { Kind: "MakeText", Node: 22, Role: "Plain" },
    { Kind: "MakeStrip", Node: 23, Leading: 21, Trailing: 22 },
    { Kind: "SetAccessibleName", Node: 23, Name: "Open tabs" },
    { Kind: "SetEntries", Node: 23, Entries: [7, 14, 16] },
    { Kind: "SetSelected", Node: 7, Selected: true },
    { Kind: "SetSelected", Node: 14, Selected: false },
    { Kind: "SetSelected", Node: 16, Selected: false },
    { Kind: "MakeWindow", Node: 24, Content: 23 },
] as const;

/** The first node that no operation of the window with the tabs makes. */
export const NextNode = 25;

/** A resize observer for jsdom, which lays out nothing, so that a test tells it when the observed elements resized. */
class FakeResizeObserver implements ResizeObserver {
    /** The elements that the observer observes. */
    public readonly Observed = new Set<Element>();

    /** The callback that the observer calls after the observed elements resized. */
    private readonly _callback: ResizeObserverCallback;

    /** Takes the callback that the observer calls after the observed elements resized. */
    public constructor(callback: ResizeObserverCallback) {
        this._callback = callback;
    }

    /** Starts to observe the element. */
    public observe(target: Element): void {
        this.Observed.add(target);
    }

    /** Stops observing the element. */
    public unobserve(target: Element): void {
        this.Observed.delete(target);
    }

    /** Stops observing every element. */
    public disconnect(): void {
        this.Observed.clear();
    }

    /** Calls the callback as after the observed elements resized. */
    public Resize(): void {
        this._callback([], this);
    }
}

/**
 * What a test fills in for the layout that jsdom does not do: the resize observers that the renderer makes in the
 * window and the font set of its document.
 */
class Layout {
    /** The resize observers that the renderer made, in their order. */
    public readonly Observers: FakeResizeObserver[] = [];

    /** The font set of the document, which tells of fonts that finished loading. */
    public readonly Fonts: EventTarget;

    /** Gives the window the resize observers and its document the font set. */
    public constructor(window: jsdom.DOMWindow) {
        const observers = this.Observers;

        /** A resize observer that the layout lists. */
        class ListedObserver extends FakeResizeObserver {
            /** Takes the callback and adds the observer to the list of the layout. */
            public constructor(callback: ResizeObserverCallback) {
                super(callback);
                observers.push(this);
            }
        }

        this.Fonts = new window.EventTarget();
        Object.defineProperty(window, "ResizeObserver", { value: ListedObserver });
        Object.defineProperty(window.document, "fonts", { value: this.Fonts });
    }

    /** The one resize observer that the renderer made. */
    public Observer(): FakeResizeObserver {
        Assert.equal(this.Observers.length, 1);
        const [observer] = this.Observers;
        Assert.ok(observer);
        return observer;
    }
}

/** The elements of a drawn tab strip. */
interface IStripElements {
    /** The element of the strip. */
    readonly Strip: HTMLElement;

    /** The element of the leading node. */
    readonly Leading: HTMLElement;

    /** The element of the trailing node. */
    readonly Trailing: HTMLElement;

    /** The elements of the entries in their order. */
    readonly Entries: readonly HTMLElement[];
}

/** A page that shows the strip window in a window whose layout the test fills in. */
export class StripPage {
    /** The layout of the window. */
    public readonly Layout: Layout;

    /** The page that shows the strip window. */
    public readonly Page: Page;

    /** Makes the window with its layout and shows in it what the operations draw, the strip window unless given. */
    public constructor(operations: readonly unknown[] = _stripWindow) {
        const window = NewWindow();
        this.Layout = new Layout(window);
        this.Page = new Page(operations, window);
    }

    /** The elements of the strip, which must be HTML elements. */
    public Elements(): IStripElements {
        const strip = this.Html(this.Page.Find(_stripSelector));
        const [leading, list, trailing] = Array.from(strip.children);
        Assert.ok(leading && list && trailing);
        return {
            Strip: strip, Leading: this.Html(leading), Trailing: this.Html(trailing),
            Entries: Array.from(list.children).map(entry => this.Html(entry)),
        };
    }

    /** The element, which must be an HTML element. */
    public Html(element: Element): HTMLElement {
        Assert.ok(element instanceof this.Page.Window.HTMLElement);
        return element;
    }

    /** Dispatches a mouse event of the type that bubbles, with the properties, at the element. */
    public Mouse(element: Element, type: string, properties: MouseEventInit): void {
        element.dispatchEvent(new this.Page.Window.MouseEvent(type, { bubbles: true, ...properties }));
    }

    /** Puts the keyboard focus on the element that the selector finds first, and gives the element. */
    public Focus(selector: string): HTMLElement {
        const element = this.Html(this.Page.Find(selector));
        element.focus();
        Assert.equal(this.Focused(), element);
        return element;
    }

    /** The element with the keyboard focus, the body while no other element has it. */
    public Focused(): Element | null {
        return this.Page.Window.document.activeElement;
    }

    /** Presses the key, with the other properties, on the element with the focus, and gives whether it was canceled. */
    public Press(key: string, properties: KeyboardEventInit = {}): boolean {
        const press = new this.Page.Window.KeyboardEvent("keydown",
            { key, code: key, bubbles: true, cancelable: true, ...properties });
        this.Focused()?.dispatchEvent(press);
        return press.defaultPrevented;
    }
}