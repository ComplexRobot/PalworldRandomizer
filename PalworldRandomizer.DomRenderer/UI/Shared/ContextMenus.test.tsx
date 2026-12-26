import Assert from "node:assert/strict";
import { test } from "node:test";
import { CancelContextMenus } from "./ContextMenus.ts";

/** Whether the menu of the web view opens on a new element of the kind. */
function Opens(name: "div" | "button" | "input" | "textarea"): boolean {
    const element = document.createElement(name);
    document.body.append(element);

    if (element instanceof HTMLInputElement) {
        element.type = "text";
    }

    return element.dispatchEvent(new MouseEvent("contextmenu", { bubbles: true, cancelable: true }));
}

await test("the menu of the web view opens in a text box and nowhere else", () => {
    CancelContextMenus(document);
    Assert.deepEqual((["div", "button", "input", "textarea"] as const).map(Opens), [false, false, true, true]);
});