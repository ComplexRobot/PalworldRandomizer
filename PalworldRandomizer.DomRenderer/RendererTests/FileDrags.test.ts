import Assert from "node:assert/strict";
import { test } from "node:test";
import type * as jsdom from "jsdom";
import { WatchFileDrags } from "../Browser/FileDrags.ts";
import { NewWindow } from "./NewWindow.ts";

/** The part of a user agent that names each system, and the one that names each browser. */
const _agents = { Windows: "Windows NT", Linux: "Linux", Chrome: "Chrome/", Firefox: "Firefox/" } as const;

/**
 * Sends the element the event of a drag that holds what the type names. Gives what the pointer then shows, or null when
 * the page leaves the drag to the browser.
 */
function Drag(page: jsdom.DOMWindow, element: Element, type: string, holds: string): string | null {
    const event = new page.MouseEvent(type, { bubbles: true, cancelable: true, clientX: 3, clientY: 4 });
    const data: Pick<DataTransfer, "types" | "dropEffect"> = { types: [holds], dropEffect: "none" };
    Object.defineProperty(event, "dataTransfer", { value: data });
    return element.dispatchEvent(event) ? null : data.dropEffect;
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
    Assert.equal(Drag(page, box, "dragenter", "Files"), "copy");
    Drag(page, page.document.body, "dragleave", "Files");
    Assert.equal(Drag(page, box, "dragover", "Files"), "copy");
    Drag(page, box, "dragleave", "Files");
    Assert.deepEqual(kinds, ["3 4", "3 4", "3 4", "Left"]);
});

await test("a drag is left to the browser when it holds no file, and refused when no box takes it", () => {
    const page = NewWindow();
    const places: number[] = [];
    WatchFileDrags(page.document, drag => {
        places.push(drag.Kind === "Over" ? drag.Place.Left : 0);
        return false;
    });
    Assert.equal(Drag(page, page.document.body, "dragenter", "text/plain"), null);
    Assert.equal(Drag(page, page.document.body, "dragover", "text/plain"), null);
    Assert.equal(Drag(page, page.document.body, "dragenter", "Files"), "none");
    Assert.equal(Drag(page, page.document.body, "dragover", "Files"), "none");
    Assert.deepEqual(places, [3, 3]);
});

await test("Chromium on Linux gets no refusal beside the boxes, after which it would lose a drop", context => {
    let present = "";
    context.mock.getter(navigator, "userAgent", () => present);

    /** What the pointer shows beside the boxes in the browser of the user agent. */
    function EffectIn(agent: string): string | null {
        present = agent;
        const page = NewWindow();
        WatchFileDrags(page.document, () => false);
        return Drag(page, page.document.body, "dragenter", "Files");
    }

    Assert.equal(EffectIn(`${_agents.Linux} ${_agents.Chrome}`), "copy");
    Assert.equal(EffectIn(`${_agents.Linux} ${_agents.Firefox}`), "none");
    Assert.equal(EffectIn(`${_agents.Windows} ${_agents.Chrome}`), "none");
});