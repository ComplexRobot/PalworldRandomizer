import Assert from "node:assert/strict";
import { test, type TestContext } from "node:test";
import { TabCommands } from "./TabCommands.ts";
import { TabDrag } from "./TabDrag.ts";

/** The width of each entry in the tests. */
const _width = 100;

/** The height of each row of the strip in the tests. */
const _height = 40;

/** The number of entries in a row of the strip in the tests. */
const _rowLength = 3;

/** The tabs 1 to 5, of which 5 is selected, with their drag, in a strip whose second row starts with the tab 4. */
class DraggedTabs {
    /** The tabs of the window. */
    public readonly Tabs = new TabCommands();

    /** The drag of the tabs. */
    public readonly Drag = new TabDrag(this.Tabs);

    /** Makes the tabs in a window whose time stands still. */
    public constructor(context: TestContext) {
        context.mock.timers.enable({ apis: ["setTimeout"] });
        [2, 3, 4, 5].forEach(() => {
            this.Tabs.Add();
        });
    }

    /** The numbers of the tabs, with the closed ones, in the order of the strip. */
    public get Order(): readonly number[] {
        return this.Tabs.State.getState().Tabs.map(tab => tab.Id);
    }

    /** Presses the left button in the middle of the entry at the place, which is the tab of the number. */
    public Press(id: number, place: number): void {
        this.Drag.Press(id, this.PointAt(place, 0.5), this.AreaAt(place));
    }

    /** Moves the pointer to the fraction of the width of the entry at the place, and returns whether it drags a tab. */
    public MoveTo(place: number, across: number, isLeftButtonDown = true): boolean {
        return this.MovePointer(this.PointAt(place, across), isLeftButtonDown) !== null;
    }

    /** Moves the pointer to the point, and returns the place of the tab 5 in the strip, counted from 1. */
    public PlaceAfter(left: number, top: number): number {
        this.MovePointer({ Left: left, Top: top }, true);
        return this.Order.indexOf(5) + 1;
    }

    /** Moves the pointer to the point and lets the tab follow it, in a strip with empty space at the end of a row. */
    private MovePointer(...move: Parameters<TabDrag["Move"]>): ReturnType<TabDrag["Follow"]> {
        const entries = Array.from(Array(this.Order.length + 1).keys(), entry => this.AreaAt(entry));
        this.Drag.Move(...move);
        return this.Drag.Follow(() => [{ left: 0, top: 0, right: 350, bottom: 80 }, ...entries]);
    }

    /** The point at the fraction of the width of the entry at the place, halfway down. */
    private PointAt(place: number, across: number): Parameters<TabDrag["Press"]>[1] {
        const area = this.AreaAt(place);
        return { Left: area.left + _width * across, Top: area.top + _height / 2 };
    }

    /** The area of the entry at the place, counted from 0. */
    private AreaAt(place: number): Pick<DOMRect, "left" | "top" | "right" | "bottom"> {
        const left = place % _rowLength * _width;
        const top = Math.floor(place / _rowLength) * _height;
        return { left, top, right: left + _width, bottom: top + _height };
    }
}

await test("a tab goes after an entry when dragged onto its right half, and before it on its left half", context => {
    const strip = new DraggedTabs(context);
    strip.Press(1, 0);
    Assert.equal(strip.MoveTo(1, 0.25), true);
    Assert.deepEqual(strip.Order, [1, 2, 3, 4, 5]);
    strip.MoveTo(1, 0.75);
    Assert.deepEqual(strip.Order, [2, 1, 3, 4, 5]);
    strip.MoveTo(0, 0.75);
    Assert.deepEqual(strip.Order, [2, 1, 3, 4, 5]);
    strip.MoveTo(0, 0.25);
    Assert.deepEqual(strip.Order, [1, 2, 3, 4, 5]);
});

await test("a tab goes from the last row to the first place, and over the plus to the last place", context => {
    const strip = new DraggedTabs(context);
    strip.Press(5, 4);
    strip.MoveTo(0, 0.25);
    Assert.deepEqual(strip.Order, [5, 1, 2, 3, 4]);
    strip.MoveTo(5, 0.25);
    Assert.deepEqual(strip.Order, [1, 2, 3, 4, 5]);
    strip.MoveTo(5, 0.75);
    Assert.deepEqual(strip.Order, [1, 2, 3, 4, 5]);
});

await test("a tab goes past the Undo item of a closed tab", context => {
    const strip = new DraggedTabs(context);
    strip.Tabs.Close(2);
    strip.Press(1, 0);
    strip.MoveTo(1, 0.75);
    Assert.deepEqual(strip.Order, [2, 1, 3, 4, 5]);
    Assert.deepEqual(strip.Tabs.State.getState().ClosedIds, [2]);
});

await test("a press becomes a drag once the pointer has moved more than 4 pixels", context => {
    const strip = new DraggedTabs(context);
    strip.Press(1, 0);
    Assert.equal(strip.MoveTo(0, 0.54), false);
    Assert.equal(strip.MoveTo(0, 0.55), true);
    Assert.equal(strip.MoveTo(0, 0.5), true);
});

await test("a move with the left button up ends the drag for good", context => {
    const strip = new DraggedTabs(context);
    strip.Press(1, 0);
    Assert.equal(strip.MoveTo(1, 0.25), true);
    Assert.equal(strip.MoveTo(2, 0.75, false), false);
    Assert.equal(strip.MoveTo(2, 0.75), false);
    Assert.deepEqual(strip.Order, [1, 2, 3, 4, 5]);
});

await test("no move moves a tab after the end of the drag or without a press on a tab", context => {
    const strip = new DraggedTabs(context);
    Assert.equal(strip.MoveTo(2, 0.75), false);
    strip.Press(1, 0);
    Assert.equal(strip.MoveTo(1, 0.25), true);
    strip.Drag.End();
    Assert.equal(strip.MoveTo(2, 0.75), false);
    Assert.deepEqual(strip.Order, [1, 2, 3, 4, 5]);
});

await test("closing the dragged tab ends the drag, also when the tab comes back", context => {
    const strip = new DraggedTabs(context);
    strip.Press(2, 1);
    Assert.equal(strip.MoveTo(1, 0.75), true);
    strip.Tabs.Close(2);
    Assert.equal(strip.MoveTo(3, 0.75), false);
    strip.Tabs.Restore(2);
    Assert.equal(strip.MoveTo(3, 0.75), false);
    Assert.deepEqual(strip.Order, [1, 2, 3, 4, 5]);
});

await test("a point beside the entries means the end of its row, or the nearest point in the strip", context => {
    const strip = new DraggedTabs(context);
    strip.Press(5, 4);
    Assert.deepEqual([strip.PlaceAfter(340, 20), strip.PlaceAfter(340, 60)], [4, 5]);
    Assert.deepEqual([strip.PlaceAfter(-50, -50), strip.PlaceAfter(900, 900)], [1, 5]);
});

await test("the order follows a pointer between two rows only once it has moved 4 pixels", context => {
    const strip = new DraggedTabs(context);
    strip.Press(5, 4);
    Assert.deepEqual([39, 40, 39, 43].map(top => strip.PlaceAfter(50, top)), [2, 2, 2, 4]);
});