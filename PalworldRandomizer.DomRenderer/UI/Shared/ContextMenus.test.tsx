import Assert from "node:assert/strict";
import { test } from "node:test";
import { CancelContextMenus } from "./ContextMenus.ts";

/** Whether the menu of the web view opens on a new element of the kind, an input being one of the type. */
function Opens(name: "div" | "button" | "input" | "textarea", type = "text"): boolean {
    const element = document.createElement(name);
    document.body.append(element);

    if (element instanceof HTMLInputElement) {
        element.type = type;
    }

    return element.dispatchEvent(new MouseEvent("contextmenu", { bubbles: true, cancelable: true }));
}

await test("the menu of the web view opens in a text box and nowhere else", () => {
    CancelContextMenus(document);
    Assert.deepEqual((["div", "button", "input", "textarea"] as const).map(name => Opens(name)),
        [false, false, true, true]);
    Assert.deepEqual(["search", "checkbox"].map(type => Opens("input", type)), [true, false]);
});