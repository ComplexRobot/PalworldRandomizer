import Assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import { AddPopovers, IsOpen } from "./TestPopovers.ts";
import { WarningMark } from "./WarningMark.tsx";

/** The text of the mark. */
const _text = "planted";

/** Draws a mark between two other buttons, and returns its button. */
function DrawMark(): HTMLElement {
    render(<>
        <button type="button">Before</button>
        <WarningMark Text={_text} />
        <button type="button">After</button>
    </>);
    return screen.getByRole("button", { name: _text });
}

/** Moves the mouse from the one element to the other, of which the browser tells the page. */
function MoveMouse(from: HTMLElement, to: HTMLElement): void {
    const move: PointerEventInit = { relatedTarget: to };
    fireEvent.pointerOut(from, move);
}

/** The text of the open message, or null while none is open. */
function Message(): string | null {
    const message = document.querySelector(".warning-message");
    return message !== null && IsOpen(message) ? message.textContent : null;
}

AddPopovers();
afterEach(cleanup);

await test("the message opens under the mouse, stays while the mouse goes to it and closes after it", () => {
    const mark = DrawMark();
    Assert.equal(Message(), null);
    MoveMouse(screen.getByText("Before"), mark);
    Assert.equal(Message(), _text);
    const message = screen.getByText(_text);
    MoveMouse(mark, message);
    Assert.equal(Message(), _text);
    MoveMouse(message, screen.getByText("After"));
    Assert.equal(Message(), null);
});

await test("the message opens with the keyboard focus, and Escape or the next Tab closes it", async () => {
    DrawMark();
    await userEvent.tab();
    await userEvent.tab();
    Assert.equal(Message(), _text);
    await userEvent.keyboard("{Escape}");
    Assert.equal(Message(), null);
    await userEvent.tab({ shift: true });
    await userEvent.tab();
    Assert.equal(Message(), _text);
    await userEvent.tab();
    Assert.equal(Message(), null);
});

await test("the message opens at a tap of the finger and closes at a tap beside it", async () => {
    const mark = DrawMark();
    const user = userEvent.setup();
    await user.pointer({ keys: "[TouchA]", target: mark });
    Assert.equal(Message(), _text);
    await user.pointer({ keys: "[TouchA]", target: screen.getByText("Before") });
    Assert.equal(Message(), null);
});