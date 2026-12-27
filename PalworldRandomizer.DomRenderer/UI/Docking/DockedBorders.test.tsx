import Assert from "node:assert/strict";
import { afterEach, beforeEach, mock, test } from "node:test";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import { type ReactNode, useState } from "react";
import { ReleaseAtOnce } from "../Shared/TestReleases.ts";
import type { Arrangement } from "./Arrangement.ts";
import { SetHidden } from "./ArrangementRules.ts";
import { DockedBorders } from "./DockedBorders.tsx";
import { FittedArrangement } from "./FittedArrangement.ts";
import type { IAreaSize } from "./IAreaSize.ts";
import { Column, Part, Row } from "./TestArrangements.ts";

/** The pixels of a rem in these tests. */
const _rem = 10;

/** The size of the area in rem, 1000 pixels in each direction. */
const _size: IAreaSize = { Width: 100, Height: 100 };

/** A list beside a column of a status above the main part. */
const _arrangement: Arrangement = Row(1, Part("List", 0.25), Column(0.75, Part("Status", 0.5), Part("Main", 0.5)));

/** A place of the pointer, as user-event takes it. */
type PointerPlace = Exclude<Parameters<typeof userEvent.pointer>[0], string | readonly unknown[]>;

/** What tells the browser's events of the mouse from those of other pointers. */
const _mouse: Readonly<Pick<PointerEventInit, "pointerId" | "isPrimary">> = { pointerId: 1, isPrimary: true };

/** What an area with borders starts with. */
interface IAreaProperties {
    /** The arrangement at first. */
    readonly First: Arrangement;
}

/** The borders of an arrangement that takes each change. */
function Area(properties: IAreaProperties): ReactNode {
    const [arrangement, setArrangement] = useState(properties.First);
    return <DockedBorders Arrangement={arrangement} NameOf={part => `The ${part}`} OnChange={setArrangement}
        Shown={FittedArrangement(arrangement, _size)} Size={_size} />;
}

/** Draws the borders of the arrangement in the area. */
function DrawArea(arrangement = _arrangement): void {
    render(<Area First={arrangement} />);
}

/** The border after the parts of the name. */
function Border(name = "The List"): HTMLElement {
    return screen.getByRole("separator", { name });
}

/** The percentage that each border tells, in their order. */
function Positions(): readonly number[] {
    return screen.getAllByRole("separator").map(border => Number(border.getAttribute("aria-valuenow")));
}

/** The mouse on the border at the point of the window. */
function At(left: number, top: number, name?: string): PointerPlace {
    return { target: Border(name), coords: { clientX: left, clientY: top } };
}

/** Presses the left button on the border of the list and drags it to the right by 100 pixels. */
async function DragList(user = userEvent.setup()): Promise<typeof user> {
    await user.pointer([{ keys: "[MouseLeft>]", ...At(250, 10) }, At(300, 10), At(350, 10)]);
    return user;
}

beforeEach(() => {
    document.documentElement.style.fontSize = `${String(_rem)}px`;
});
afterEach(cleanup);

await test("each border is a separator with the parts before it, its direction and its position", () => {
    DrawArea();
    Assert.deepEqual(screen.getAllByRole("separator").map(border =>
        ["aria-label", "aria-orientation", "aria-valuenow", "aria-valuemin", "aria-valuemax", "tabindex"]
            .map(name => border.getAttribute(name))),
    [["The List", "vertical", "25", "0", "100", "0"], ["The Status", "horizontal", "50", "0", "100", "0"]]);
});

await test("a border before a column goes by all open parts of it", () => {
    const column = Column(0.75, Part("Status", 0.5), Part("Main", 0.5));
    DrawArea(Row(1, column, Part("Results", 0.25)));
    Assert.ok(Border("The Status, The Main"));
    cleanup();
    DrawArea(SetHidden(Row(1, column, Part("Results", 0.25)), "Status", true));
    Assert.equal(screen.getAllByRole("separator").length, 1);
    Assert.ok(Border("The Main"));
});

await test("a border follows the mouse while the button is down, and stays after the release", async () => {
    DrawArea();
    const border = Border();
    const user = await DragList();
    Assert.deepEqual(Positions(), [35, 50]);
    Assert.equal(border.getAttribute("data-dragged"), "true");
    await user.pointer("[/MouseLeft]");
    Assert.equal(border.getAttribute("data-dragged"), "false");
    await user.pointer(At(600, 10));
    Assert.deepEqual(Positions(), [35, 50]);
    Assert.ok(Border() === border);
});

await test("a release right after a move without the button leaves the border where the pointer came up", async () => {
    DrawArea();
    await userEvent.pointer({ keys: "[MouseLeft>]", ...At(250, 10) });
    ReleaseAtOnce(Border(), { clientX: 350, clientY: 10 });
    Assert.deepEqual(Positions(), [35, 50]);
    Assert.equal(Border().getAttribute("data-dragged"), "false");
});

await test("a border in a column follows the mouse up and down alone", async () => {
    DrawArea();
    const user = userEvent.setup();
    const status = "The Status";
    await user.pointer([{ keys: "[MouseLeft>]", ...At(500, 500, status) }, At(900, 400, status)]);
    Assert.deepEqual(Positions(), [25, 40]);
});

await test("a dragged border stops where a part has its least size", async () => {
    DrawArea();
    const user = await DragList();
    await user.pointer(At(-500, 10));
    Assert.deepEqual(Positions(), [20, 50]);
    await user.pointer(At(5000, 10));
    Assert.deepEqual(Positions(), [80, 50]);
});

await test("a border starts from the size that shows, which a part that is too small does not have", async () => {
    DrawArea(Row(1, Part("List", 0.01), Part("Main", 0.99)));
    Assert.deepEqual(Positions(), [20]);
    const user = await DragList();
    Assert.deepEqual(Positions(), [30]);
    await user.keyboard("{Escape}");
    Assert.deepEqual(Positions(), [20]);
});

await test("Escape brings the sizes from before the drag back, and the mouse then moves nothing", async () => {
    DrawArea();
    const onKey = mock.fn();
    window.addEventListener("keydown", onKey);
    const user = await DragList();
    await user.keyboard("{Escape}");
    Assert.deepEqual(Positions(), [25, 50]);
    Assert.equal(Border().getAttribute("data-dragged"), "false");
    Assert.equal(onKey.mock.callCount(), 0);
    await user.pointer([At(600, 10), "[/MouseLeft]"]);
    Assert.deepEqual(Positions(), [25, 50]);
    await user.keyboard("{Escape}");
    window.removeEventListener("keydown", onKey);
    Assert.equal(onKey.mock.callCount(), 1);
});

await test("a window that loses the focus and a lost pointer end the drag and keep the sizes", async () => {
    for (const end of ["blur", "pointerCancel", "lostPointerCapture"] as const) {
        DrawArea();
        const user = await DragList();
        fireEvent[end](end === "blur" ? window : Border(), _mouse);
        Assert.equal(Border().getAttribute("data-dragged"), "false", end);
        await user.pointer(At(600, 10));
        Assert.deepEqual(Positions(), [35, 50], end);
        cleanup();
    }
});

await test("the arrow keys of its direction, Home and End move a border, and the others do nothing", async () => {
    DrawArea();
    const user = userEvent.setup();
    Border().focus();
    await user.keyboard("{ArrowRight>5/}");
    Assert.deepEqual(Positions(), [30, 50]);
    await user.keyboard("{ArrowLeft>5/}{ArrowUp}{ArrowDown}");
    Assert.deepEqual(Positions(), [25, 50]);
    await user.keyboard("{Home}");
    Assert.deepEqual(Positions(), [20, 50]);
    await user.keyboard("{End}");
    Assert.deepEqual(Positions(), [80, 50]);
    Border("The Status").focus();
    await user.keyboard("{ArrowDown>5/}{ArrowLeft}");
    Assert.deepEqual(Positions(), [80, 55]);
    await user.keyboard("{ArrowUp>5/}");
    Assert.deepEqual(Positions(), [80, 50]);
});

await test("the number pad moves a border while Num Lock is off, and types its numbers while it is on", () => {
    DrawArea();
    const presses: readonly (readonly [string, string, number])[] = [
        ["ArrowRight", "Numpad6", 26], ["ArrowLeft", "Numpad4", 25], ["End", "Numpad1", 80], ["Home", "Numpad7", 20],
        ["6", "Numpad6", 20],
    ];
    presses.forEach(([key, code, position]) => {
        const press: KeyboardEventInit = { key, code };
        fireEvent.keyDown(Border(), press);
        Assert.deepEqual(Positions(), [position, 50], `${key} of ${code}`);
    });
});

await test("a border cancels the keys that move it and leaves those of the browser and the app alone", () => {
    DrawArea();
    const presses: readonly (readonly [KeyboardEventInit, boolean])[] = [
        [{ key: "ArrowLeft" }, false], [{ key: "ArrowUp" }, true], [{ key: "ArrowLeft", altKey: true }, true],
        [{ key: "Tab" }, true],
    ];
    presses.forEach(([press, isLeft]) => {
        Assert.equal(fireEvent.keyDown(Border(), press), isLeft, JSON.stringify(press));
    });
});