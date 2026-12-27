import Assert from "node:assert/strict";
import { test } from "node:test";
import type * as jsdom from "jsdom";
import { WatchFileDrags } from "../Browser/FileDrags.ts";
import { NewWindow } from "./NewWindow.ts";

/** Sends the element the event of a drag that holds what the types name. Gives whether a listener took the drag. */
function Drag(page: jsdom.DOMWindow, element: Element, type: string, holds: string): boolean {
    const event = new page.MouseEvent(type, { bubbles: true, cancelable: true, clientX: 3, clientY: 4 });
    Object.defineProperty(event, "dataTransfer", { value: { types: [holds], dropEffect: "none", items: [] } });
    return !element.dispatchEvent(event);
}

await test("a drag with files tells each place, and that it left only when it leaves the page", () => {
    const page = NewWindow();
    const box = page.document.body.appendChild(page.document.createElement("textarea"));
    const kinds: string[] = [];
    WatchFileDrags(page.document, drag => {
        kinds.push(drag.Kind === "Over" ? `${String(drag.Place.Left)} ${String(drag.Place.Top)}` : drag.Kind);
        return true;
    });
    Drag(page, page.document.body, "dragenter", "Files");
    Drag(page, box, "dragenter", "Files");
    Drag(page, page.document.body, "dragleave", "Files");
    Assert.equal(Drag(page, box, "dragover", "Files"), true);
    Drag(page, box, "dragleave", "Files");
    Assert.deepEqual(kinds, ["3 4", "Left"]);
});

await test("a drag is left to the page when it holds no file, or when no box takes it", () => {
    const page = NewWindow();
    const places: number[] = [];
    WatchFileDrags(page.document, drag => {
        places.push(drag.Kind === "Over" ? drag.Place.Left : 0);
        return false;
    });
    Assert.equal(Drag(page, page.document.body, "dragover", "text/plain"), false);
    Assert.equal(Drag(page, page.document.body, "dragover", "Files"), false);
    Assert.deepEqual(places, [3]);
});