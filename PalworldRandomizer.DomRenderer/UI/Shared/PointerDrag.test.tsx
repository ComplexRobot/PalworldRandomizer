import Assert from "node:assert/strict";
import { afterEach, mock, test } from "node:test";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import type { MouseEventHandler } from "react";
import { PointerDragHandlers } from "./PointerDrag.ts";
import { MoveWithoutButton, ReleaseAtOnce } from "./TestReleases.ts";
import { RunOnMac } from "./TestSystem.ts";

/** How far the pointer goes in the tests before a drag starts. */
const _reach = 4;

/** A place of the pointer, as user-event takes it. */
type PointerPlace = Exclude<Parameters<typeof userEvent.pointer>[0], string | readonly unknown[]>;

/** What tells the events of the mouse with the left button down. */
const _pressed: Readonly<Pick<PointerEventInit, "pointerId" | "isPrimary" | "button" | "buttons">> =
    { pointerId: 1, isPrimary: true, button: 0, buttons: 1 };

/** Draws an element that the user drags, with a button in it, and returns the list of what the drag reports. */
function DrawHandle(onClick: MouseEventHandler = mock.fn()): readonly string[] {
    const reports: string[] = [];
    render(<div data-testid="handle" {...PointerDragHandlers(start => {
        reports.push(`press ${String(start.Left)}`);
        return {
            Reach: _reach,

            /** Notes the point. */
            Move(point) {
                reports.push(`move ${String(point.Left)}`);
            },

            /** Notes how the drag ended. */
            End(ending) {
                reports.push(ending);
            },
        };
    })}>
        <button type="button" onClick={onClick}>Inside</button>
    </div>);
    return reports;
}

/** The element that the user drags. */
function Handle(): HTMLElement {
    return screen.getByTestId("handle");
}

/** Sends the element an event of the mouse, which presses the left button unless the details say something else. */
function Send(type: "pointerDown" | "pointerMove" | "pointerCancel", details: PointerEventInit = {}): void {
    fireEvent[type](Handle(), { ..._pressed, ...details });
}

/** The pointer on the button inside the element, at the distance from the left side of the window. */
function At(left: number): PointerPlace {
    return { target: screen.getByRole("button"), coords: { clientX: left } };
}

/** Presses the left button and drags the element by 10 pixels. */
async function Drag(user = userEvent.setup()): Promise<typeof user> {
    await user.pointer([{ keys: "[MouseLeft>]", ...At(10) }, At(20)]);
    return user;
}

/** Whether the browser would still do what it does on an event of the type on the element. */
function KeepsDefault(type: "selectstart" | "dragstart" | "wheel"): boolean {
    return fireEvent(Handle(), new window.Event(type, { bubbles: true, cancelable: true }));
}

afterEach(() => {
    cleanup();
    mock.restoreAll();
});

await test("a press becomes a drag once the pointer is past the reach, and the release ends it", async () => {
    const reports = DrawHandle();
    const user = userEvent.setup();
    await user.pointer([{ keys: "[MouseLeft>]", ...At(10) }, At(14)]);
    Assert.deepEqual(reports, ["press 10"]);
    await user.pointer([At(15), At(12), "[/MouseLeft]", At(40)]);
    Assert.deepEqual(reports, ["press 10", "move 15", "move 12", "move 12", "Released"]);
});

await test("a click on a button in the element works, and the release after a drag clicks nothing", async () => {
    const onClick = mock.fn();
    const reports = DrawHandle(onClick);
    const user = userEvent.setup();
    await user.click(screen.getByRole("button"));
    Assert.equal(onClick.mock.callCount(), 1);
    Assert.equal(reports.length, 1);
    await Drag(user);
    await user.pointer("[/MouseLeft]");
    Assert.equal(onClick.mock.callCount(), 1);
    await user.click(screen.getByRole("button"));
    Assert.equal(onClick.mock.callCount(), 2);
});

await test("the release after a drag that Escape ended clicks nothing, and a click by the keyboard works", async () => {
    const onClick = mock.fn();
    const reports = DrawHandle(onClick);
    const user = await Drag();
    await user.keyboard("{Escape}");
    Assert.deepEqual(reports, ["press 10", "move 20", "Escaped"]);
    await user.pointer("[/MouseLeft]");
    Assert.equal(onClick.mock.callCount(), 0);
    screen.getByRole("button").focus();
    await user.keyboard("{Enter}");
    Assert.equal(onClick.mock.callCount(), 1);
});

await test("a press that arrives as a move of the pointer starts a drag, and ends the one before", () => {
    const reports = DrawHandle();
    Send("pointerMove", { clientX: 10 });
    Send("pointerMove", { button: -1, clientX: 20 });
    Send("pointerMove", { clientX: 30 });
    Send("pointerMove", { button: -1, clientX: 40 });
    Assert.deepEqual(reports, ["press 10", "move 20", "Lost", "press 30", "move 40"]);
});

await test("the release of the left button ends the drag while another button is down", async () => {
    const reports = DrawHandle();
    await Drag();
    Send("pointerMove", { button: 2, buttons: 3, clientX: 30 });
    Send("pointerMove", { button: 0, buttons: 2, clientX: 30 });
    Send("pointerMove", { button: -1, buttons: 2, clientX: 40 });
    Assert.deepEqual(reports, ["press 10", "move 20", "move 30", "move 30", "Released"]);
});

await test("a release right after a move without the button ends the drag where the pointer came up", async () => {
    const reports = DrawHandle();
    await Drag();
    ReleaseAtOnce(Handle(), { clientX: 40 });
    await userEvent.pointer({ keys: "[MouseLeft>]", ...At(10) });
    ReleaseAtOnce(Handle(), { clientX: 50 });
    Assert.deepEqual(reports, ["press 10", "move 20", "move 40", "Released", "press 10", "move 50", "Released"]);
});

await test("a drag whose release the page missed is lost once the moves without the button go on", async () => {
    const reports = DrawHandle();
    await Drag();
    MoveWithoutButton(Handle(), { clientX: 30 }, 1000);
    MoveWithoutButton(Handle(), { clientX: 40 }, 1100);
    Assert.deepEqual(reports, ["press 10", "move 20"]);
    MoveWithoutButton(Handle(), { clientX: 50 }, 1101);
    Assert.deepEqual(reports, ["press 10", "move 20", "Lost"]);
});

await test("a press after a release that the page missed loses the drag", async () => {
    const reports = DrawHandle();
    await Drag();
    MoveWithoutButton(Handle(), { clientX: 30 }, 1000);
    Send("pointerDown", { clientX: 40 });
    Assert.deepEqual(reports, ["press 10", "move 20", "Lost", "press 40"]);
});

await test("a press that Safari tells after the button came up starts a drag too", () => {
    const reports = DrawHandle();
    Send("pointerDown", { buttons: 0, clientX: 10 });
    ReleaseAtOnce(Handle(), { clientX: 40 });
    Assert.deepEqual(reports, ["press 10", "move 40", "Released"]);
});

await test("a cancel, the window without the focus and a lost capture lose the drag", async () => {
    const ends = [() => {
        Send("pointerCancel");
    }, () => {
        fireEvent.blur(window);
    }, () => {
        fireEvent.lostPointerCapture(Handle(), _pressed);
    }];

    for (const end of ends) {
        const reports = DrawHandle();
        await Drag();
        end();
        Send("pointerMove", { button: -1, clientX: 50 });
        Assert.deepEqual(reports, ["press 10", "move 20", "Lost"]);
        cleanup();
    }
});

await test("another pointer and a control in the element that loses the focus or the pointer end nothing", async () => {
    const reports = DrawHandle();
    await Drag();
    const button = screen.getByRole("button");
    fireEvent.blur(button);
    fireEvent.lostPointerCapture(button, _pressed);
    Send("pointerCancel", { pointerId: 2 });
    Send("pointerMove", { button: -1, clientX: 30 });
    Assert.deepEqual(reports, ["press 10", "move 20", "move 30"]);
});

await test("an element that leaves the page ends its drag", async () => {
    const reports = DrawHandle();
    await Drag();
    cleanup();
    fireEvent.pointerMove(document.body, _pressed);
    Assert.deepEqual(reports, ["press 10", "move 20", "Lost"]);
});

await test("a second finger, the right button and Control on a Mac start no drag", async context => {
    const reports = DrawHandle();
    Send("pointerDown", { isPrimary: false });
    Send("pointerDown", { button: 2, buttons: 2 });
    RunOnMac(context);
    Send("pointerDown", { ctrlKey: true });
    await userEvent.pointer(At(50));
    Assert.deepEqual(reports, []);
});

await test("the browser selects and drags nothing from the press on, and the wheel rests during a drag", async () => {
    DrawHandle();
    const types = ["selectstart", "dragstart", "wheel"] as const;
    Assert.deepEqual(types.map(KeepsDefault), [true, true, true]);
    const user = userEvent.setup();
    await user.pointer({ keys: "[MouseLeft>]", ...At(10) });
    Assert.deepEqual(types.map(KeepsDefault), [false, false, true]);
    await user.pointer(At(20));
    Assert.deepEqual(types.map(KeepsDefault), [false, false, false]);
    await user.pointer("[/MouseLeft]");
    Assert.deepEqual(types.map(KeepsDefault), [true, true, true]);
});