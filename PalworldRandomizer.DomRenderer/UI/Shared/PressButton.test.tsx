import Assert from "node:assert/strict";
import { afterEach, mock, test } from "node:test";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import { PressButton } from "./PressButton.tsx";
import { RunOnMac } from "./TestSystem.ts";

/** Draws a press button, and returns a function that tells how often it acted. */
function DrawButton(): () => number {
    const onPress = mock.fn();
    render(<PressButton OnPress={onPress}>Press</PressButton>);
    return () => onPress.mock.callCount();
}

/** The button. */
function Button(): HTMLElement {
    return screen.getByRole("button", { name: "Press" });
}

/**
 * Dispatches what assistive technology makes the browser dispatch, a press that counts no clicks and then a click that
 * counts the clicks.
 */
function ClickByAssistiveTechnology(clicks: number): void {
    const press: MouseEventInit = { detail: 0 };
    const click: MouseEventInit = { detail: clicks };
    fireEvent.mouseDown(Button(), press);
    fireEvent.mouseUp(Button(), press);
    fireEvent.click(Button(), click);
}

/** Clicks the button with the left mouse button while Control is held. */
async function ClickWithControl(): Promise<void> {
    const user = userEvent.setup();
    await user.keyboard("{Control>}");
    await user.pointer({ keys: "[MouseLeft]", target: Button() });
}

afterEach(cleanup);

await test("the button acts on the press of the left mouse button and not on its release", async () => {
    const count = DrawButton();
    const user = userEvent.setup();
    await user.pointer({ keys: "[MouseLeft>]", target: Button() });
    Assert.equal(count(), 1);
    await user.pointer("[/MouseLeft]");
    Assert.equal(count(), 1);
});

await test("the right mouse button does nothing", async () => {
    const count = DrawButton();
    await userEvent.pointer({ keys: "[MouseRight]", target: Button() });
    Assert.equal(count(), 0);
});

await test("a click with Control held does nothing on a Mac, and acts once on every other system", async context => {
    const count = DrawButton();
    await ClickWithControl();
    Assert.equal(count(), 1);
    RunOnMac(context);
    await ClickWithControl();
    Assert.equal(count(), 1);
    await userEvent.click(Button());
    Assert.equal(count(), 2);
});

await test("the press and the click of assistive technology act once, also after a click of the mouse", async () => {
    const count = DrawButton();
    ClickByAssistiveTechnology(1);
    Assert.equal(count(), 1);
    ClickByAssistiveTechnology(0);
    Assert.equal(count(), 2);
    await userEvent.click(Button());
    Assert.equal(count(), 3);
    ClickByAssistiveTechnology(1);
    Assert.equal(count(), 4);
});

await test("Enter acts once, also after a click of the mouse", async () => {
    const count = DrawButton();
    await userEvent.click(Button());
    Button().focus();
    await userEvent.keyboard("{Enter}");
    Assert.equal(count(), 2);
});