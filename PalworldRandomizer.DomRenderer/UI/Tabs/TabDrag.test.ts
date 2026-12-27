import Assert from "node:assert/strict";
import { test, type TestContext } from "node:test";
import { PartNames } from "../Docking/ArrangementRules.ts";
import { DockedEdge } from "./DockedTabs.ts";
import { TabCommands } from "./TabCommands.ts";
import { TabDrag } from "./TabDrag.ts";

/** What gives the drag the areas of the strip and of its entries. */
type Measure = Parameters<TabDrag["Follow"]>[0];

/** The width of each entry in the tests. */
const _width = 100;

/** The height of each row of the strip in the tests. */
const _height = 40;

/** The number of entries in a row of the strip in the tests. */
const _rowLength = 3;

/** The window of the tests, which goes far below its strip. */
const _frame: ReturnType<Measure>[number] = { left: 0, top: 0, right: 900, bottom: 700 };

/** The widths of the tabs 1 to 10 in a strip where two orders ask for each other while the tab 4 is dragged. */
const _flipWidths: readonly number[] = [82, 293, 105, 232, 286, 69, 167, 192, 74, 94];

/** The width of the plus of that strip. */
const _flipPlusWidth = 40;

/** The height of each row of that strip. */
const _flipHeight = 46;

/** The size of the window of that strip and of its scroll bar, and the room at the two ends of the first row. */
const _flipWindow = { Width: 383, Height: 322, BarWidth: 15, LeftEnd: 36, RightEnd: 300 } as const;

/** The area of that window. */
const _flipFrame: ReturnType<Measure>[number] = {
    left: 0, top: 0, right: _flipWindow.Width, bottom: _flipWindow.Height,
};

/** The areas of that strip and of its entries of the widths. A strip higher than the window shows the scroll bar. */
function FlowAreas(widths: readonly number[], width: number = _flipWindow.Width): ReturnType<Measure> {
    let left: number = _flipWindow.LeftEnd;
    let row = 0;
    const entries = widths.map((entryWidth): ReturnType<Measure>[number] => {
        if (left + entryWidth > (row === 0 ? width - _flipWindow.RightEnd : width)) {
            row += 1;
            left = 0;
        }

        const start = left;
        left += entryWidth;
        return { left: start, top: row * _flipHeight, right: left, bottom: (row + 1) * _flipHeight };
    });
    const bottom = (row + 1) * _flipHeight;
    return bottom > _flipWindow.Height && width === _flipWindow.Width
        ? FlowAreas(widths, width - _flipWindow.BarWidth) : [{ left: 0, top: 0, right: width, bottom }, ...entries];
}

/** The tabs 1 to 5, of which 5 is selected, with their drag, in a strip whose second row starts with the tab 4. */
class DraggedTabs {
    /** The tabs of the window. */
    public readonly Tabs = new TabCommands();

    /** The drag of the tabs. */
    public readonly Drag = new TabDrag(this.Tabs);

    /** How far the window is scrolled down. */
    private _down = 0;

    /** Makes the tabs in a window whose time stands still. */
    public constructor(context: TestContext) {
        context.mock.timers.reset();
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

    /** Scrolls the window down as far as told, and returns the place of the tab 5 in the strip, counted from 1. */
    public PlaceAfterScroll(down: number): number {
        this._down = down;
        this.Follow();
        return this.Order.indexOf(5) + 1;
    }

    /** Moves the pointer to the point and lets the tab follow it. */
    private MovePointer(...move: Parameters<TabDrag["Move"]>): ReturnType<TabDrag["Follow"]> {
        this.Drag.Move(...move);
        return this.Follow();
    }

    /** Lets the tab follow the pointer, in a strip with empty space at the end of a row. */
    private Follow(): ReturnType<TabDrag["Follow"]> {
        const entries = Array.from(Array(this.Order.length + 1).keys(), entry => this.AreaAt(entry));
        const strip: ReturnType<Measure>[number] = { left: 0, top: -this._down, right: 350, bottom: 80 - this._down };
        return this.Drag.Follow(() => [_frame, strip, ...entries]);
    }

    /** The point at the fraction of the width of the entry at the place, halfway down. */
    private PointAt(place: number, across: number): Parameters<TabDrag["Press"]>[1] {
        const area = this.AreaAt(place);
        return { Left: area.left + _width * across, Top: area.top + _height / 2 };
    }

    /** The area of the entry at the place, counted from 0. */
    private AreaAt(place: number): Pick<DOMRect, "left" | "top" | "right" | "bottom"> {
        const left = place % _rowLength * _width;
        const top = Math.floor(place / _rowLength) * _height - this._down;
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
    Assert.deepEqual([strip.PlaceAfter(-50, -50), strip.PlaceAfter(850, 95)], [1, 5]);
});

await test("the order follows a pointer between two rows only once it has moved 4 pixels", context => {
    const strip = new DraggedTabs(context);
    strip.Press(5, 4);
    Assert.deepEqual([39, 40, 39, 43].map(top => strip.PlaceAfter(50, top)), [2, 2, 2, 4]);
});

await test("the order follows the tabs that scroll under a pointer that rests, there and back", context => {
    const strip = new DraggedTabs(context);
    strip.Press(5, 4);
    Assert.equal(strip.PlaceAfter(50, 20), 2);
    Assert.deepEqual([40, 0, 40].map(down => strip.PlaceAfterScroll(down)), [4, 2, 4]);
});

await test("a dragged tab comes to rest when only one of two orders shows the scroll bar", () => {
    const tabs = new TabCommands();
    _flipWidths.slice(1).forEach(() => {
        tabs.Add();
    });
    const drag = new TabDrag(tabs);
    drag.Press(4, { Left: 0, Top: 0 }, { left: 0, top: 0, right: 232, bottom: 46 });
    drag.Move({ Left: 84, Top: 184 }, true);
    const rests = Array.from(Array(50), () => {
        const before = tabs.State.getState();
        const widths = before.Tabs.map(tab => _flipWidths[tab.Id - 1] ?? 0);
        drag.Follow(() => [_flipFrame, ...FlowAreas([...widths, _flipPlusWidth])]);
        return tabs.State.getState() === before;
    });
    Assert.deepEqual([rests[0], rests.at(-1)], [false, true]);
});

/** The names of the middle and of the docked tabs in the order of the arrangement. */
function DockedParts(tabs: TabCommands): readonly string[] {
    return PartNames(tabs.State.getState().Arrangement);
}

await test("a release near each edge below the strip docks the tab there, in its place before the drag", context => {
    const points = { Left: [10, 400], Right: [890, 400], Top: [450, 110], Bottom: [450, 690] } as const;
    const docked = Object.values(points).map(([left, top]) => {
        const strip = new DraggedTabs(context);
        strip.Press(5, 4);
        Assert.equal(strip.PlaceAfter(50, 20), 2);
        Assert.equal(strip.PlaceAfter(left, top), 5);
        Assert.deepEqual(DockedParts(strip.Tabs), ["Middle"]);
        strip.Drag.Drop();
        Assert.deepEqual(strip.Order, [1, 2, 3, 4, 5]);
        return DockedEdge(strip.Tabs.State.getState(), 5);
    });
    Assert.deepEqual(docked, Object.keys(points));
});

await test("a release over the middle brings a docked tab back, and leaves one that is not docked there", context => {
    const strip = new DraggedTabs(context);
    strip.Tabs.Dock(5, "Left");
    ["docked", "in the middle"].forEach(state => {
        strip.Press(5, 4);
        strip.PlaceAfter(450, 400);
        Assert.deepEqual(strip.Drag.Target.getState(), { TabId: 5, Spot: "Middle" });
        strip.Drag.Drop();
        Assert.deepEqual(DockedParts(strip.Tabs), ["Middle"], state);
    });
    Assert.deepEqual(strip.Order, [1, 2, 3, 4, 5]);
});

await test("a pointer a little below the strip still reorders, and one that comes back does so again", context => {
    const strip = new DraggedTabs(context);
    strip.Press(5, 4);
    Assert.deepEqual([strip.PlaceAfter(40, 95), strip.Drag.Target.getState()], [4, null]);
    Assert.equal(strip.PlaceAfter(40, 400), 5);
    Assert.equal(strip.Drag.Target.getState()?.Spot, "Left");
    Assert.equal(strip.PlaceAfter(40, 95), 5);
    Assert.equal(strip.Drag.Target.getState()?.Spot, "Top");
    Assert.deepEqual([strip.PlaceAfter(40, 60), strip.Drag.Target.getState()], [4, null]);
    strip.Drag.Drop();
    Assert.deepEqual(DockedParts(strip.Tabs), ["Middle"]);
});

await test("a release outside the window and every other end of a drag dock nothing", context => {
    const ends: readonly ((drag: TabDrag) => void)[] = [
        drag => {
            drag.Move({ Left: 450, Top: 710 }, true);
        },
        drag => {
            drag.Move({ Left: 450, Top: 690 }, false);
        },
        drag => {
            drag.End();
        },
        drag => {
            drag.Cancel();
        },
    ];
    ends.forEach(end => {
        const strip = new DraggedTabs(context);
        strip.Press(5, 4);
        strip.PlaceAfter(450, 690);
        Assert.equal(strip.Drag.Target.getState()?.Spot, "Bottom");
        end(strip.Drag);
        strip.PlaceAfterScroll(0);
        Assert.equal(strip.Drag.Target.getState(), null);
        strip.Drag.Drop();
        Assert.deepEqual(DockedParts(strip.Tabs), ["Middle"]);
    });
});

await test("a canceled drag puts the tab back beside the tabs before it, also when the strip has changed", context => {
    const strip = new DraggedTabs(context);
    strip.Press(3, 2);
    strip.MoveTo(0, 0.25);
    Assert.deepEqual(strip.Order, [3, 1, 2, 4, 5]);
    strip.Drag.Cancel();
    Assert.deepEqual(strip.Order, [1, 2, 3, 4, 5]);
    strip.Press(3, 2);
    strip.MoveTo(0, 0.25);
    strip.Tabs.Add();
    strip.Tabs.Move(5, 1);
    Assert.deepEqual(strip.Order, [3, 5, 1, 2, 4, 6]);
    strip.Drag.Cancel();
    Assert.deepEqual(strip.Order, [5, 1, 2, 3, 4, 6]);
    Assert.equal(strip.MoveTo(0, 0.25), false);
});

await test("closing a tab that lies over the pages takes the target of its drag away", context => {
    const strip = new DraggedTabs(context);
    strip.Press(5, 4);
    strip.PlaceAfter(10, 400);
    strip.Tabs.Close(5);
    strip.PlaceAfterScroll(0);
    Assert.equal(strip.Drag.Target.getState(), null);
    Assert.equal(strip.Drag.IsDragging, false);
});

await test("a release over the pages selects a tab that the press left unselected", context => {
    const strip = new DraggedTabs(context);
    ([[10, "Left"], [450, null]] as const).forEach(([left, edge]) => {
        strip.Tabs.Select(5);
        strip.Press(2, 1);
        strip.PlaceAfter(left, 400);
        Assert.equal(strip.Tabs.State.getState().SelectedId, 5);
        strip.Drag.Drop();
        Assert.equal(strip.Tabs.State.getState().SelectedId, 2);
        Assert.equal(DockedEdge(strip.Tabs.State.getState(), 2), edge);
    });
});

await test("a drag to the bottom of a window full of tabs leaves the strip", () => {
    const tabs = new TabCommands();
    tabs.Add();
    const drag = new TabDrag(tabs);
    const areas: ReturnType<Measure> = [
        { left: 0, top: 0, right: 400, bottom: 300 },
        { left: 0, top: 0, right: 100, bottom: 500 },
        { left: 0, top: 0, right: 100, bottom: 40 },
        { left: 0, top: 40, right: 100, bottom: 80 },
        { left: 0, top: 80, right: 100, bottom: 500 },
    ];
    drag.Press(1, { Left: 50, Top: 20 }, { left: 0, top: 0, right: 100, bottom: 40 });
    drag.Move({ Left: 50, Top: 270 }, true);
    drag.Follow(() => areas);
    Assert.equal(drag.Target.getState(), null);
    drag.Move({ Left: 200, Top: 299 }, true);
    drag.Follow(() => areas);
    Assert.deepEqual(drag.Target.getState(), { TabId: 1, Spot: "Bottom" });
});