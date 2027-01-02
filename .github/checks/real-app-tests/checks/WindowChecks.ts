// The system moves, sizes, maximizes and minimizes the window and hands the page the input. A test of the logic stands
// in for the system, so it cannot show that both agree on the place of the window, the parts of its edge and the keys.
import Assert from "node:assert/strict";
import type { App } from "../driver/App.ts";
import { ControlsOf } from "../driver/ControlsOf.ts";
import type { ICheck } from "../driver/ICheck.ts";
import type { InputStep } from "../driver/InputStep.ts";
import type { IPageProbe } from "../driver/IPageProbe.ts";
import type { IWindowState } from "../driver/IWindowState.ts";
import { LateError } from "../driver/LateError.ts";
import { LeastSize, StartSize } from "../driver/WindowSizes.ts";
import { MinimizedWindowCheck, RequireAnswersWhileMinimized } from "./MinimizedWindow.ts";
import { FreeScreen, OpenTab, WaitForText } from "./PageSteps.ts";
import { PlaceOf, QuickParts, WindowMoves } from "./WindowMoves.ts";
import type { WindowPlace } from "./WindowPlace.ts";

/** The probe, for the functions that run in the page. */
declare const probe: IPageProbe;

/** The distances of the quick presses: within the reach of a click, and beyond it. */
const _quickWays: readonly (readonly [number, number])[] = [[0, 10], [1, -10], [4, 10]];

/** The distance of the fast drags. */
const _fastWay = 20;

/**
 * The sides and corners of the window, each with its side along both axes: -1 for left or top, 1 for right or bottom,
 * and 0 for neither.
 */
const _edges: readonly (readonly [string, readonly [number, number]])[] = [
    ["Left", [-1, 0]], ["Top", [0, -1]], ["Right", [1, 0]], ["Bottom", [0, 1]], ["Left Top", [-1, -1]],
    ["Right Top", [1, -1]], ["Left Bottom", [-1, 1]], ["Right Bottom", [1, 1]],
];

/** How many moves along the edge of the screen a drag makes before its release, at first and at most. */
const [_edgeSteps, _mostEdgeSteps] = [20, 80];

/**
 * How far each edge is dragged into the window and back. Out of it, Windows would fill the whole height of the screen
 * near its end, and the screen of a machine without a monitor hardly has more room than the window.
 */
const _edgeWay = 10;

/** How long the system may take to give the window the half of the screen after the release, in milliseconds. */
const _halfLimit = 2000;

/** How far inside the window a drag takes hold of an edge. */
const _edgeInset = 2;

/**
 * The way of the first fast drag, right down or left up, on which the window has the more room. Near the end of the
 * screen, xfwm4 moves the window to that end and not with the pointer.
 */
async function RoomyWay(app: App): Promise<number> {
    const { Top: top, Height: height } = await app.Settled();
    const screenHeight = await app.Page(() => screen.height * devicePixelRatio);
    return screenHeight - top - height > top ? _fastWay : -_fastWay;
}

/** Opens the menu of the first tab with the right button. */
async function OpenTabMenu(app: App): Promise<void> {
    const spot = await app.Spot("[role=tab]");
    await app.Input({ Move: spot }, { Down: 3 }, { Up: 3 });
    await app.Until("the menu of the tab", () => probe.All("[role=menu]").length > 0);
}

/** Requires that the menu closed. */
async function RequireNoMenu(app: App): Promise<void> {
    await app.Until("the menu closed", () => probe.All("[role=menu]").length === 0);
}

/** The place of the window after a drag of the edge by the way. */
function Resized([left, top, width, height]: WindowPlace, [across, down]: readonly [number, number],
    [right, below]: readonly [number, number]): WindowPlace {
    return [across < 0 ? left + right : left, down < 0 ? top + below : top, width + across * right,
        height + down * below];
}

/** Where a drag of the side of the window presses along one axis, in its middle part for no side of the axis. */
function HoldOf(start: number, size: number, side: number): number {
    if (side === 0) {
        return start + Math.round(size / 3);
    }

    return side < 0 ? start + _edgeInset : start + size - 1 - _edgeInset;
}

/** The way along one axis that moves the side into the window. */
function InwardWay(side: number): number {
    return side > 0 ? -_edgeWay : _edgeWay;
}

/** Drags each edge and corner of the window there and back. */
async function DragEdges(app: App, moves: WindowMoves): Promise<void> {
    for (const [name, sides] of _edges) {
        for (const direction of [1, -1]) {
            const place = PlaceOf(await app.Settled());
            const [left, top, width, height] = place;
            const from = [HoldOf(left, width, sides[0]), HoldOf(top, height, sides[1])] as const;
            const way = [InwardWay(sides[0]) * direction, InwardWay(sides[1]) * direction] as const;
            const what = `a drag of the edge ${name} by ${way.join(", ")}`;
            const goal = Resized(place, sides, way);
            await moves.DragEdge(what, from, way, goal);
            await app.Input({ Up: 1 });
            await moves.RequirePlace(what, goal);
        }
    }
}

/** Requires that the window is maximized and that its page has the size and shows the button that restores it. */
async function RequireMaximized(app: App): Promise<void> {
    await app.Window("the maximized window", state => state.IsMaximized && !state.IsMouseHeld);
    await app.Until("the button Restore in a page that fills the window", (scale: number) =>
        probe.Named(".window-button", "Restore") !== undefined
        && Math.abs(innerWidth * scale - screen.availWidth * devicePixelRatio) <= 2 * scale, app.Scale);
}

/** How many pixels the window may lie beside the corner of the screen when it fills the left half. */
const _halfPlaceError = 8;

/** How many pixels its width and its height may then differ from those of the half. */
const _halfSizeError = 16;

/** Whether the window fills the left half of the free area of the size. */
function IsHalf(state: IWindowState, [width, height]: readonly [number, number]): boolean {
    return !state.IsMouseHeld && Math.abs(state.Left) <= _halfPlaceError && state.Top <= _halfPlaceError
        && Math.abs(state.Width - width / 2) <= _halfSizeError && Math.abs(state.Height - height) <= _halfSizeError;
}

/**
 * Drags the window to the left edge of the screen and releases it there. The system tells nobody when it is ready to
 * give the window the half of the screen, so a drag that came too early for it starts again.
 */
async function FillLeftHalf(app: App, moves: WindowMoves, [width, height]: readonly [number, number]): Promise<void> {
    const middle = Math.round(height / 2);
    const first = PlaceOf(app.System.State).join();

    for (let steps = _edgeSteps; ; steps *= 2) {
        await moves.DragAcross(await moves.EmptyStrip(), [0, middle], state => PlaceOf(state).join() !== first);

        for (let step = 1; step <= steps; step++) {
            await app.Input({ Move: [0, middle + step] });
            await app.Settled();
        }

        await app.Input({ Up: 1 });

        try {
            await app.Window("the window in the left half of the screen", state => IsHalf(state, [width, height]),
                _halfLimit);
            return;
        } catch (error: unknown) {
            if (steps >= _mostEdgeSteps || !(error instanceof LateError)) {
                throw error;
            }

            moves.CountRepeat(error);
        }
    }
}

/** How many pixels beside the middle of a tab the pointer ends, so that its last place is a new one. */
const _aside = 5;

/** The checks of the window that the window manager of the system has a part in. */
export const WindowChecks: readonly ICheck[] = [
    {
        Name: "The empty strip moves the window exactly in quick and fast drags, and a click there leaves it",
        Kind: "Window",

        /** Presses and drags the strip. */
        async Run(stage) {
            const app = await stage.NewPage();
            const moves = new WindowMoves(app, stage);

            const way = await RoomyWay(app);

            for (const [twitch, distance] of _quickWays) {
                await moves.QuickPress(twitch, 0);
                await moves.QuickPress(distance, distance);
                await OpenTabMenu(app);
                await moves.FastDrag(way);
                await RequireNoMenu(app);
                await moves.FastDrag(-way);
            }

            await OpenTab(app);
        },
    },
    {
        Name: "Each edge and corner resizes the window exactly, and down to its least size alone",
        Kind: "Window",

        /** Drags the edges. */
        async Run(stage) {
            const app = await stage.NewPage();
            const moves = new WindowMoves(app, stage);
            await DragEdges(app, moves);
            const [left, top, width, height] = PlaceOf(await app.Settled());
            const corner = [left + width - 1 - _edgeInset, top + height - 1 - _edgeInset] as const;
            const goal: WindowPlace = [left, top, ...LeastSize];
            const way = [LeastSize[0] - width, LeastSize[1] - height] as const;
            await moves.DragEdge("a drag to the least size", corner, way, goal);
            await app.Input({ Move: [corner[0] + way[0] - _edgeWay, corner[1] + way[1] - _edgeWay] });
            await app.Settled();
            await app.Input({ Up: 1 });
            await moves.RequirePlace("a drag beyond the least size", goal);
        },
    },
    {
        Name: "The maximize button and a double-click fill the screen and bring the window back, and so does a drag",
        Kind: "Window",

        /** Maximizes the window in each way and restores it. */
        async Run(stage) {
            const app = await stage.NewPage();
            const moves = new WindowMoves(app, stage);
            const before = PlaceOf(await app.Settled());
            await OpenTabMenu(app);
            await app.ClickWindowButton("Maximize");
            await RequireMaximized(app);
            await RequireNoMenu(app);
            // A user pushes the pointer to the end of the screen and clicks there.
            await OpenTab(app);
            await app.ClickAt([(await app.SpotAt("[role=tab]", 0))[0], app.System.State.Top]);
            await app.Until("the first tab after a click on the top edge above it", () =>
                probe.All("[role=tab]")[0]?.getAttribute("aria-selected") === "true");
            await app.ClickWindowButton("Restore");
            await moves.RequirePlace("a click on the button Restore", before);
            await moves.DoubleClickStrip();
            await RequireMaximized(app);
            await moves.DoubleClickStrip();
            await moves.RequirePlace("a second double-click", before);
            const area = await app.Spot(".move-area");

            // Windows takes these presses itself, and the page hears of none.
            const steps: readonly InputStep[] = [{ Move: area }, { Down: 1 }, { Up: 1 }, { Down: 1 }, { Up: 1 }];

            for (const step of steps) {
                await app.Input(step);
                await app.Settled();
            }

            await RequireMaximized(app);
            const { Left: left, Top: top, Width: width, Height: height } = app.System.State;
            const middle = [left + Math.round(width / 2), top + Math.round(height / 2)] as const;
            await moves.DragAcross(await moves.EmptyStrip(), middle, state => !state.IsMaximized
                && state.Width === before[2] && state.Height === before[3]);
            await app.Input({ Up: 1 });
            const after = await app.Window("the window at its size under the pointer", state => !state.IsMouseHeld
                && !state.IsMaximized && state.Width === before[2] && state.Height === before[3]
                && state.Left <= middle[0] && middle[0] <= state.Left + state.Width);
            Assert.equal(after.IsMinimized, false);
        },
    },
    {
        Name: "The window fills the left half of the screen after a drag to its left edge, and gets its size back",
        Kind: "Window",

        /** Drags the window to the edge and away. */
        async Run(stage) {
            const app = await stage.NewPage();
            const moves = new WindowMoves(app, stage);
            const [, , ...size] = PlaceOf(await app.Settled());
            const [width, height] = await FreeScreen(app);
            await FillLeftHalf(app, moves, [width, height]);
            await moves.DragAcross(await moves.EmptyStrip(), [Math.round(width / 2), Math.round(height / 2)],
                state => [state.Width, state.Height].join() === size.join());
            await app.Input({ Up: 1 });
            await app.Window("the window at its size", state => !state.IsMouseHeld
                && [state.Width, state.Height].join() === size.join());
        },
    },
    {
        Name: MinimizedWindowCheck,
        Kind: "Window",

        /** Minimizes the window with its button. */
        async Run(stage) {
            const app = await stage.NewPage();
            await RequireAnswersWhileMinimized(app, () => app.Click(".window-button", "Minimize"),
                () => ControlsOf(app.System).Restore());
        },
    },
    {
        Name: "A window that the user minimizes during the splash comes back complete",
        Kind: "Window",

        /**
         * Minimizes the window before the page shows. The driver looks for what covers it only after the restore,
         * because that can take longer than the splash.
         */
        async Run(stage) {
            const running = await stage.Launch(stage.NewUserWithFiles(), {}, { IsUncoveredLater: true });
            await running.Phase("SplashShown");
            await ControlsOf(running).Minimize();
            Assert.equal(running.PhaseCount("UIShown"), 0, "the page showed before the window was minimized");
            await running.Phase("PageAnswered");
            await ControlsOf(running).Restore();
            await stage.Uncover(running);
            const app = await stage.Use(running);
            Assert.deepEqual([app.System.State.Width, app.System.State.Height], StartSize);
            await OpenTab(app);
        },
    },
    {
        Name: "A drag docks a tab beside another page and brings it back, and the window stays at its place",
        Kind: "Window",
        IsForMac: true,

        /** Drags a tab within the window, which has to stay, and out of it. */
        async Run(stage) {
            const app = await stage.NewPage();
            await app.Type("one");
            await WaitForText(app, "one");
            await OpenTab(app);
            await app.Type("two");
            await app.Until("the second tab", () => probe.Pages() === "tab, tab*; two*");
            const before = PlaceOf(await app.Settled());
            const [left, top, width, height] = before;
            const middle = top + Math.round(height / 2);
            const { TitleBarShift: shift } = app.System;
            const [tabLeft, tabTop] = await app.Spot("[role=tab]");
            await app.Press([tabLeft, tabTop - shift]);
            // The app has to dock with what the last move tells, because no other one follows.
            await app.Input({ Move: [left + 40, middle] }, { Up: 1 });
            await app.Until("the first page docked beside the second", () => probe.Pages().endsWith("one* | two"));
            const [fromLeft, fromTop] = await app.Spot("[role=tab]");
            await app.Press([fromLeft, fromTop - shift]);
            // A system that drags the window by the tab takes the drag over only after this time.
            await app.Input({ Pause: app.System.DragPause + 1 });
            await app.Input(...QuickParts.flatMap((part): readonly InputStep[] => [{ Pause: 2 }, { Move: [
                Math.round(fromLeft + (left + width / 2 - fromLeft) * part),
                Math.round(fromTop + (middle - fromTop) * part),
            ] }]));
            await app.HeardMove([Math.round(left + width / 2), middle]);
            Assert.deepEqual(PlaceOf(await app.Settled()), before, "the window during the drag of a tab");
            await app.Input({ Up: 1 });
            await app.Until("the first page back in the middle", () => probe.Pages() === "tab*, tab; one*");
            Assert.deepEqual(PlaceOf(await app.Settled()), before, "the window after the drag of a tab");
        },
    },
    {
        Name: "A release outside the window ends the drag of a tab",
        Kind: "Window",
        IsForMac: true,

        /**
         * Releases a dragged tab beside the window, and moves the pointer over the tabs again. A tab that is dragged
         * has a style, which draws it at the pointer.
         */
        async Run(stage) {
            const app = await stage.NewPage();
            await OpenTab(app);
            const before = await app.Page(() => probe.All("[role=tab]").map(tab => tab.id).join());
            const { Left: left, Top: top } = await app.Settled();
            const [fromLeft, fromTop] = await app.SpotAt("[role=tab]", 1);
            await app.Press([fromLeft, fromTop]);
            await app.Input({ Pause: 2 }, { Move: [fromLeft - 30, fromTop] }, { Pause: 2 },
                { Move: [left - 8, top - 8] }, { Up: 1 });
            const order = await app.Until("the end of the drag, with the tab in its new place", (old: string) => {
                const now = probe.All("[role=tab]").map(tab => tab.id).join();
                return now !== old && document.querySelector(".strip-entry[style]") === null ? now : null;
            }, before);
            const [first, last] = [await app.SpotAt("[role=tab]", 0), await app.SpotAt("[role=tab]", 1)];
            const end = [last[0] + _aside, last[1]] as const;
            await app.Input({ Move: last }, { Pause: 2 }, { Move: first }, { Pause: 2 }, { Move: end });
            await app.HeardMove(end);
            Assert.equal(await app.Page(() => probe.All("[role=tab]").map(tab => tab.id).join()), order,
                "the tabs after moves without a button");
        },
    },
    {
        Name: "The zoom keys draw the page at half to double its size, and the window still moves with the strip",
        Kind: "Window",

        /** Enlarges and shrinks the page. */
        async Run(stage) {
            const app = await stage.NewPage();
            const moves = new WindowMoves(app, stage);
            await app.WaitForScale(1);

            for (const [key, presses, scale] of [["=", 6, 2], ["-", 11, 0.5], ["0", 1, 1]] as const) {
                await app.Shortcut(...Array.from({ length: presses }, () => key));
                await app.WaitForScale(scale);
                await moves.FastDrag(_fastWay);
                await moves.FastDrag(-_fastWay);
                await app.Click(".strip-button[data-next]");
            }

            await app.Until("the tabs of the clicks", () => probe.All("[role=tab]").length === 4);
        },
    },
];