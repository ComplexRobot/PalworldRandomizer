import Assert from "node:assert/strict";
import { test } from "node:test";
import { CancelDrops } from "./Drops.ts";

/** What a drag tells of its data and of what a drop does with it. */
type DragData = Pick<DataTransfer, "types" | "dropEffect">;

/** The types of the data of a dragged file, picture, link and text. */
const _dragged: readonly (readonly string[])[] = [
    ["Files"], ["text/uri-list", "text/html", "Files"], ["text/uri-list", "text/plain"], ["text/plain"],
];

/** Dispatches the event of a drag of the types on the element and returns it with what the drag then tells. */
function DragOver(element: Element, type: "dragover" | "drop",
    types: readonly string[]): readonly [MouseEvent, DragData] {
    const event = new MouseEvent(type, { bubbles: true, cancelable: true });
    const data: DragData = { types, dropEffect: "copy" };
    Object.defineProperty(event, "dataTransfer", { value: data });
    element.dispatchEvent(event);
    return [event, data];
}

/** Whether the page cancels both events of a drag of the types on the element and shows that no drop does anything. */
function Refuses(element: Element, types: readonly string[]): boolean {
    const results = (["dragover", "drop"] as const).map(type => DragOver(element, type, types))
        .map(([event, data]) => event.defaultPrevented && data.dropEffect === "none");
    Assert.equal(results[0], results[1]);
    return results[0] === true;
}

/** Adds an element of the kind to the page. */
function Add(kind: "div" | "input"): HTMLElement {
    const element = document.createElement(kind);
    document.body.append(element);
    return element;
}

CancelDrops(document);

await test("a file, a picture, a link and a text dropped on the page do nothing", () => {
    const element = Add("div");
    _dragged.forEach(types => {
        Assert.equal(Refuses(element, types), true, types.join());
    });
});

await test("a text box takes a text, and no file, picture or link", () => {
    const box = Add("input");
    Assert.deepEqual(_dragged.map(types => Refuses(box, types)), [true, true, true, false]);
    box.toggleAttribute("readonly", true);
    Assert.equal(Refuses(box, ["text/plain"]), true);
});

await test("a part of the page that takes a drop itself keeps it", () => {
    const part = Add("div");
    part.addEventListener("dragover", event => {
        event.preventDefault();
    });
    const [event, data] = DragOver(part, "dragover", ["Files"]);
    Assert.equal(event.defaultPrevented, true);
    Assert.equal(data.dropEffect, "copy");
});