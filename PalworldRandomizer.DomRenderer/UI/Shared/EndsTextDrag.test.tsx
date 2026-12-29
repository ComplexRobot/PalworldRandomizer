import Assert from "node:assert/strict";
import { test } from "node:test";
import { fireEvent } from "@testing-library/react";
import { EndsTextDrag } from "./EndsTextDrag.ts";

/** Where each press of the tests lies, in pixels from the left side and from the top. */
const _start = 100;

/**
 * Whether a click so many pixels right of its press ends a drag over a text with a button in it. The click hits the
 * text or the button, while the text is selected or not.
 */
function EndsDrag(part: "text" | "button", distance: number, isSelected: boolean): boolean {
    const [text, button] = [document.createElement("p"), document.createElement("button")];
    let ends = false;
    text.append("Some text", button);
    document.body.append(text);
    text.addEventListener("click", click => {
        ends = EndsTextDrag({ Left: _start, Top: _start }, click);
    });

    if (isSelected) {
        document.getSelection()?.selectAllChildren(text);
    }

    const place: MouseEventInit = { clientX: _start + distance, clientY: _start };
    fireEvent.click(part === "text" ? text : button, place);
    document.getSelection()?.removeAllRanges();
    text.remove();
    return ends;
}

await test("a click ends a drag over the text only far from its press and with a selected text", () => {
    Assert.deepEqual([EndsDrag("text", 40, true), EndsDrag("text", -40, true)], [true, true]);
    Assert.equal(EndsDrag("text", 40, false), false);
    Assert.equal(EndsDrag("text", 2, true), false);
});

await test("a click on a button ends no drag over the text", () => {
    Assert.equal(EndsDrag("button", 10, true), false);
});