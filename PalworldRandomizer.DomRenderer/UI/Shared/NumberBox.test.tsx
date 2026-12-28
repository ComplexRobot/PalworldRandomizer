import Assert from "node:assert/strict";
import { afterEach, mock, test } from "node:test";
import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import { Activity, type ComponentProps, type ReactNode, useState } from "react";
import { TypeAtOnce } from "../GameFiles/TypeAtOnce.ts";
import { NumberBox } from "./NumberBox.tsx";
import type { PointerPlace } from "./PointerPlace.ts";
import { TestPointer } from "./TestPointer.ts";
import { LoseDrag, LostDrags } from "./TestReleases.ts";
import { RunOnTouchScreen } from "./TestSystem.ts";

/** What a test sets of the box. */
type BoxProperties = Partial<ComponentProps<typeof NumberBox>>;

/** A number box from 0 to 99 that takes each new number, as a page does. */
function PageBox(properties: BoxProperties): ReactNode {
    const { Value: first = 20, OnChange: onChange } = properties;
    const [value, setValue] = useState(first);
    return <NumberBox aria-label="Chance" Least={0} Greatest={99} {...properties} Value={value} OnChange={number => {
        setValue(number);
        onChange?.(number);
    }} />;
}

/** Draws the box, and returns a function that gives the numbers that it reported. */
function DrawBox(properties: BoxProperties = {}): () => readonly number[] {
    const onChange = mock.fn((number: number) => number);
    render(<PageBox {...properties} OnChange={onChange} />);
    return () => onChange.mock.calls.map(call => call.arguments[0]);
}

/** The box. */
function Box(): HTMLInputElement {
    return screen.getByRole<HTMLInputElement>("spinbutton");
}

/** Replaces the text in the box. */
function Type(text: string): void {
    TypeAtOnce(Box(), text);
}

/** Sends the box an event of the pointer of the type, which is at the distance across from where the tests press. */
function Send(event: "pointerDown" | "pointerMove" | "pointerUp", pointerType: string, distance: number): void {
    const details: PointerEventInit = {
        ...TestPointer, pointerType, clientX: 100 + distance, button: event === "pointerMove" ? -1 : 0,
        buttons: event === "pointerUp" ? 0 : 1,
    };
    fireEvent[event](Box(), details);
}

/** The mouse on the box at the distance across from where the tests press. */
function At(distance: number): PointerPlace {
    return { target: Box(), coords: { clientX: 100 + distance, clientY: 10 } };
}

/** Presses the left button on the box and moves the mouse across by the distance. */
async function Drag(distance: number, user = userEvent.setup()): Promise<typeof user> {
    await user.pointer([{ keys: "[MouseLeft>]", ...At(0) }, At(distance)]);
    return user;
}

/** The selected text in the box. */
function Selected(): string {
    return Box().value.slice(Box().selectionStart ?? 0, Box().selectionEnd ?? 0);
}

/** Whether the browser still does what it does at a press of the key in the box. */
function KeepsDefault(press: KeyboardEventInit): boolean {
    return fireEvent.keyDown(Box(), press);
}

afterEach(cleanup);

await test("a screen reader gets a number box with its name, number, unit and limits", () => {
    DrawBox({ Unit: "%", "aria-describedby": "description" });
    const names = ["aria-label", "aria-valuenow", "aria-valuemin", "aria-valuemax", "aria-describedby"];
    Assert.deepEqual(names.map(name => Box().getAttribute(name)), ["Chance (%)", "20", "0", "99", "description"]);
    cleanup();
    DrawBox();
    Assert.equal(Box().getAttribute("aria-label"), "Chance");
});

await test("a drag with a mouse, a pen or a finger shows each number and reports the last one at its end", () => {
    ["mouse", "pen", "touch"].forEach(pointerType => {
        const reports = DrawBox();
        Send("pointerDown", pointerType, 0);
        Send("pointerMove", pointerType, 40);
        Assert.equal(Box().value, "28", pointerType);
        Assert.equal(Box().getAttribute("aria-valuenow"), "28");
        Send("pointerMove", pointerType, -20);
        Assert.equal(Box().value, "17", pointerType);
        Assert.deepEqual(reports(), []);
        Send("pointerUp", pointerType, -20);
        Assert.equal(Box().value, "17", pointerType);
        Assert.deepEqual(reports(), [17], pointerType);
        cleanup();
    });
});

await test("a click selects the number, also one that slips by a few pixels, and the user types another", async () => {
    for (const slip of [0, 5, 8]) {
        const reports = DrawBox();
        const user = await Drag(slip);
        await user.pointer("[/MouseLeft]");
        Assert.equal(document.activeElement === Box(), true);
        Assert.deepEqual([Box().selectionStart, Box().selectionEnd], [0, 2]);
        await user.keyboard("35");
        Assert.equal(Box().value, "35", String(slip));
        Assert.deepEqual(reports(), []);
        await user.keyboard("{Enter}");
        Assert.deepEqual(reports(), [35], String(slip));
        cleanup();
    }
});

await test("the browser selects no text from a press on, and a tap on a box with the focus stays with it", context => {
    DrawBox();
    Assert.equal(fireEvent.mouseDown(Box()), false);
    Box().setSelectionRange(1, 1);
    Assert.equal(fireEvent.mouseDown(Box()), false);
    Assert.deepEqual([Box().selectionStart, Box().selectionEnd], [0, 2]);
    RunOnTouchScreen(context);
    Assert.deepEqual([fireEvent.mouseDown(Box()), fireEvent.mouseUp(Box())], [true, true]);
    Box().blur();
    Assert.deepEqual([fireEvent.mouseDown(Box()), fireEvent.mouseUp(Box())], [false, false]);
});

await test("a drag that ends a few pixels past the reach changes the number by one", async () => {
    const reports = DrawBox();
    const user = await Drag(9);
    await user.pointer("[/MouseLeft]");
    Assert.deepEqual(reports(), [21]);
});

await test("Escape takes back a drag, and the release then reports nothing", async () => {
    const reports = DrawBox();
    const user = await Drag(40);
    Assert.equal(Box().value, "28");
    await user.keyboard("{Escape}");
    Assert.equal(Box().value, "20");
    await user.pointer([At(60), "[/MouseLeft]"]);
    Assert.equal(Box().value, "20");
    Assert.deepEqual(reports(), []);
});

await test("a browser that takes the finger brings the number back, and a lost pointer keeps it", async () => {
    for (const end of LostDrags) {
        const reports = DrawBox();
        await Drag(40);
        LoseDrag(end, Box().parentElement ?? Box());
        Assert.equal(Box().value, end === "pointerCancel" ? "20" : "28", end);
        Assert.deepEqual(reports(), end === "pointerCancel" ? [] : [28], end);
        cleanup();
    }
});

await test("a drag goes on when an element in the box gives the finger to the element around the box", async () => {
    const reports = DrawBox();
    const user = await Drag(20);
    LoseDrag("lostPointerCapture", Box());
    Assert.deepEqual(reports(), []);
    await user.pointer([At(40), "[/MouseLeft]"]);
    Assert.deepEqual(reports(), [28]);
});

await test("the box takes no keys during a drag", async () => {
    const reports = DrawBox();
    const user = await Drag(40);
    await user.keyboard("{ArrowUp}5{Enter}");
    Assert.equal(Box().value, "28");
    Assert.deepEqual(reports(), []);
    await user.pointer("[/MouseLeft]");
    Assert.deepEqual(reports(), [28]);
});

await test("a drag selects the whole number at its release, and nothing while the button is down", async () => {
    const reports = DrawBox();
    const user = await Drag(40);
    Assert.deepEqual([Box().value, Selected()], ["28", ""]);
    await user.pointer("[/MouseLeft]");
    Assert.deepEqual([Box().value, Selected()], ["28", "28"]);
    await Drag(-40, user);
    await user.keyboard("{Escape}");
    Assert.deepEqual([Box().value, Selected()], ["28", ""]);
    await user.pointer(At(0));
    Assert.equal(Selected(), "");
    await user.pointer("[/MouseLeft]");
    Assert.equal(Selected(), "28");
    await user.keyboard("55{Enter}");
    Assert.deepEqual(reports(), [28, 55]);
});

await test("the whole number is selected after each key that changes it or ends an entry", () => {
    DrawBox({ Greatest: 50 });
    Box().focus();
    const presses: readonly (readonly [string | null, string, string])[] = [
        ["45", "Enter", "45"], ["12", "Escape", "45"], ["45", "Enter", "45"], ["abc", "Enter", "45"],
        [null, "ArrowUp", "46"], [null, "ArrowDown", "45"], ["70", "ArrowUp", "50"], [null, "ArrowUp", "50"],
        [null, "Enter", "50"], [null, "Escape", "50"],
    ];
    presses.forEach(([text, key, number]) => {
        if (text === null) {
            Box().setSelectionRange(1, 1);
        } else {
            Type(text);
        }

        KeepsDefault({ key });
        Assert.deepEqual([Box().value, Selected()], [number, number], `${String(text)}, ${key}`);
    });
});

await test("a caret and an unfinished entry stay when the window loses the focus and gets it back", () => {
    DrawBox();
    Box().focus();
    Assert.equal(Selected(), "20");
    Box().setSelectionRange(1, 1);
    ["20", "345"].forEach(text => {
        fireEvent.blur(Box());
        fireEvent.focus(Box());
        Assert.deepEqual([Box().value, Box().selectionStart, Box().selectionEnd], [text, 1, 1]);
        Type("345");
        Box().setSelectionRange(1, 1);
    });
    act(() => {
        Box().blur();
    });
    Box().focus();
    Assert.equal(Selected(), "99");
});

await test("a typed number shows at once and counts at Enter or when the user leaves the box", () => {
    const reports = DrawBox();
    Type("45");
    Assert.equal(Box().value, "45");
    Assert.equal(Box().getAttribute("aria-valuenow"), "45");
    Assert.deepEqual(reports(), []);
    Assert.equal(KeepsDefault({ key: "Enter" }), false);
    Assert.deepEqual(reports(), [45]);
    Type("50");
    fireEvent.blur(Box());
    Assert.deepEqual(reports(), [45, 50]);
    fireEvent.blur(Box());
    Type("050");
    fireEvent.blur(Box());
    Assert.equal(Box().value, "50");
    Assert.deepEqual(reports(), [45, 50]);
});

await test("a typed number counts when another tab hides the page", () => {
    const onChange = mock.fn((number: number) => number);
    const box = <NumberBox aria-label="Chance" Least={0} Greatest={99} Value={20} OnChange={onChange} />;
    const { rerender } = render(<Activity mode="visible">{box}</Activity>);
    Type("45");
    rerender(<Activity mode="hidden">{box}</Activity>);
    Assert.deepEqual(onChange.mock.calls.map(call => call.arguments[0]), [45]);
});

await test("Escape takes back an unfinished entry, and is left alone without one", () => {
    const reports = DrawBox();
    Type("45");
    Assert.equal(KeepsDefault({ key: "Escape" }), false);
    Assert.equal(Box().value, "20");
    Assert.equal(KeepsDefault({ key: "Escape" }), true);
    fireEvent.blur(Box());
    Assert.deepEqual(reports(), []);
});

await test("an entry that is no number brings back the last value, and one past a limit gives the limit", () => {
    const reports = DrawBox({ Least: 1 });
    Type("abc");
    fireEvent.blur(Box());
    Assert.equal(Box().value, "20");
    Assert.deepEqual(reports(), []);
    Type("500");
    fireEvent.blur(Box());
    Assert.equal(Box().value, "99");
    Type("0");
    fireEvent.blur(Box());
    Assert.equal(Box().value, "1");
    Assert.deepEqual(reports(), [99, 1]);
});

await test("each arrow key up or down reports a step, and goes on from the typed number", () => {
    const reports = DrawBox();
    Assert.equal(KeepsDefault({ key: "ArrowUp" }), false);
    Assert.equal(KeepsDefault({ key: "ArrowDown", code: "Numpad2" }), false);
    Type("98");
    Assert.equal(KeepsDefault({ key: "ArrowUp" }), false);
    Assert.equal(KeepsDefault({ key: "ArrowUp" }), false);
    Assert.equal(Box().value, "99");
    Assert.deepEqual(reports(), [21, 20, 99]);
    Assert.equal(KeepsDefault({ key: "ArrowLeft" }), true);
    Assert.equal(KeepsDefault({ key: "ArrowDown", shiftKey: true }), true);
    Assert.deepEqual(reports(), [21, 20, 99]);
});

await test("the keys that compose a character by several presses change nothing", () => {
    const reports = DrawBox();
    Type("45");
    ["ArrowUp", "Escape", "Enter"].forEach(key => {
        Assert.equal(KeepsDefault({ key, isComposing: true }), true, key);
    });
    Assert.equal(Box().value, "45");
    Assert.deepEqual(reports(), []);
});

await test("a drag goes on from the typed number, and Escape brings the typed number back", async () => {
    const reports = DrawBox();
    Box().focus();
    Type("45");
    const user = await Drag(40);
    Assert.equal(Box().value, "53");
    await user.keyboard("{Escape}");
    await user.pointer("[/MouseLeft]");
    Assert.equal(Box().value, "45");
    Assert.deepEqual(reports(), []);
    await Drag(40, user);
    await user.pointer("[/MouseLeft]");
    Assert.equal(Box().value, "53");
    Assert.deepEqual(reports(), [53]);
});

await test("another value takes the place of a typed number that does not count yet", () => {
    const onChange = mock.fn();
    const attributes = { "aria-label": "Chance", Least: 0, Greatest: 99, OnChange: onChange };
    const { rerender } = render(<NumberBox {...attributes} Value={20} />);
    Type("45");
    rerender(<NumberBox {...attributes} Value={30} />);
    Assert.equal(Box().value, "30");
    fireEvent.blur(Box());
    Assert.equal(onChange.mock.callCount(), 0);
});

await test("a disabled box shows its number, and no input changes it", async () => {
    const reports = DrawBox({ disabled: true });
    Assert.equal(Box().disabled, true);
    const user = await Drag(40);
    Assert.equal(Box().value, "20");
    await user.pointer("[/MouseLeft]");
    ["ArrowUp", "ArrowDown", "Enter"].forEach(key => {
        KeepsDefault({ key });
    });
    Type("45");
    fireEvent.blur(Box());
    Assert.equal(Box().value, "20");
    Assert.equal(Box().getAttribute("aria-valuenow"), "20");
    cleanup();
    Assert.deepEqual(reports(), []);
});

await test("a touch screen offers the keys for whole numbers or for decimals", () => {
    DrawBox();
    Assert.equal(Box().inputMode, "numeric");
    cleanup();
    const reports = DrawBox({ IsDecimal: true, Greatest: 99999 });
    Assert.equal(Box().inputMode, "decimal");
    Type("0,5");
    fireEvent.blur(Box());
    Assert.equal(Box().value, "0.5");
    Assert.deepEqual(reports(), [0.5]);
});