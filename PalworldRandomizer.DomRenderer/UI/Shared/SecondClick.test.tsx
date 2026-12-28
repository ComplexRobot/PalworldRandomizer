import Assert from "node:assert/strict";
import { afterEach, mock, test } from "node:test";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import { DropSecondClick } from "./SecondClick.ts";
import { ClickAt, EndClicks } from "./TestClicks.ts";
import { HasFocus } from "./TestFocus.ts";

/** Draws a button that drops a second click, and a switch that lies under the pointer after a click on the button. */
function DrawBoth() {
    const onPress = mock.fn();
    EndClicks();
    render(<>
        <button type="button" onClick={event => {
            DropSecondClick(event.nativeEvent);
        }}>Opener</button>
        <input type="checkbox" onPointerDown={onPress} onMouseDown={onPress} />
    </>);
    const control = screen.getByRole<HTMLInputElement>("checkbox");
    return { Opener: screen.getByRole("button"), Switch: control, OnPress: onPress };
}

/** Clicks by the keyboard, which the browser counts as no click of a pointer. */
function ClickByKey(element: HTMLElement): void {
    const click: MouseEventInit = { detail: 0 };
    fireEvent.click(element, click);
}

afterEach(cleanup);

await test("the later clicks of a double-click do nothing, and the next first click counts", async () => {
    const { Opener: opener, Switch: control } = DrawBoth();
    const click = "[MouseLeft]";
    await userEvent.pointer([
        { keys: click, target: opener }, { keys: click, target: control }, { keys: click, target: control },
    ]);
    Assert.equal(control.checked, false);
    Assert.ok(!HasFocus(control));
    await userEvent.click(control);
    Assert.equal(control.checked, true);
    Assert.ok(HasFocus(control));
});

await test("a quick click of the mouse on another place counts", () => {
    const { Opener: opener, Switch: control } = DrawBoth();
    ClickAt(opener);
    ClickAt(control, { Time: 120, Distance: 10 });
    Assert.equal(control.checked, true);
});

await test("the later taps of a finger or a pen near the first one do nothing, whatever the browser counts", () => {
    (["touch", "pen"] as const).forEach(pointer => {
        [{ Time: 120, Distance: 0 }, { Time: 250, Distance: 12 }].forEach(way => {
            const { Opener: opener, Switch: control, OnPress: onPress } = DrawBoth();
            ClickAt(opener, { Pointer: pointer });
            ClickAt(control, { ...way, Pointer: pointer });
            ClickAt(control, { ...way, Pointer: pointer, Time: way.Time + 400 });
            Assert.equal(control.checked, false, `${pointer}, ${JSON.stringify(way)}`);
            Assert.equal(onPress.mock.callCount(), 0);
            cleanup();
        });
    });
});

await test("a quick tap on another place counts, and so does a later one on the same place", () => {
    [{ Time: 120, Distance: 40 }, { Time: 120, Distance: -40, Count: 2 }, { Time: 900, Distance: 0 }].forEach(way => {
        const { Opener: opener, Switch: control } = DrawBoth();
        ClickAt(opener, { Pointer: "touch" });
        ClickAt(control, { ...way, Pointer: "touch" });
        Assert.equal(control.checked, true, JSON.stringify(way));
        ClickAt(control, { ...way, Pointer: "touch", Time: way.Time + 100 });
        Assert.equal(control.checked, false);
        cleanup();
    });
});

await test("a click by a key counts after a click of a pointer and between two taps", () => {
    const { Opener: opener, Switch: control } = DrawBoth();
    ClickAt(opener, { Pointer: "touch" });
    ClickByKey(control);
    Assert.equal(control.checked, true);
    ClickAt(control, { Pointer: "touch", Time: 120 });
    Assert.equal(control.checked, true);
    ClickByKey(control);
    Assert.equal(control.checked, false);
});

await test("after a click by a key on the button, the next click counts", () => {
    const { Opener: opener, Switch: control } = DrawBoth();
    ClickByKey(opener);
    ClickAt(control, { Count: 2 });
    Assert.equal(control.checked, true);
});