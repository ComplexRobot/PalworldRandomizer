import type { IPoint } from "../../../../PalworldRandomizer.DomRenderer/UI/Shared/IPoint.ts";
import { Contains, IsNear, IsSameBox, LiesInWindow } from "../page/Boxes.ts";
import { DropArea } from "../page/DropArea.ts";
import { Found } from "../page/Found.ts";
import type { ITest } from "../page/ITest.ts";
import { LeastWindow } from "../page/LeastWindow.ts";
import {
    At, Count, EndOf, Focus, IsShown, Need, PageButton, Pages, PlaceInUse, Plus, StartOf, Strip, Tab, TextOf,
} from "../page/Looks.ts";
import { OpenTabs } from "../page/OpenTabs.ts";
import type { Target } from "../page/Target.ts";
import type { TestApp } from "../page/TestApp.ts";
import { Words } from "../page/Texts.ts";
import { Stays } from "../page/Waiting.ts";

/** The places to which a drag can bring the page of a tab. */
const _places = ["Left", "Right", "Top", "Bottom", "Middle"] as const;

/** The mark of the second tab in the text of the strip at each place. */
const _marks = { Left: "2<*", Right: "2>*", Top: "2^*", Bottom: "2v*", Middle: "2*" } as const;

/** The share of the height below the strip that belongs to the top edge, as in DropSpots.ts of the app. */
const _edgeShare = 1 / 3;

/** The most pixels below the strip that belong to the top edge, as in DropSpots.ts of the app. */
const _mostDepth = 96;

/** A place below the strip at the edge of what the window shows of the pages, or in the middle of it. */
function DropAt(place: (typeof _places)[number]): Target {
    return () => {
        const top = Math.max(Need(".tab-strip").getBoundingClientRect().bottom, 0);
        const middle = Math.round((top + innerHeight) / 2);
        const across = Math.round(innerWidth / 2);

        // The middle of what belongs to the top edge, since the strip keeps a pointer that is a little below it.
        const down = Math.round(top + Math.min((innerHeight - top) * _edgeShare, _mostDepth) / 2);
        const places = {
            Left: { Left: 5, Top: middle }, Right: { Left: innerWidth - 5, Top: middle },
            Top: { Left: across, Top: down },
            Bottom: { Left: across, Top: innerHeight - 5 }, Middle: { Left: across, Top: middle },
        };
        return places[place];
    };
}

/** The place in the lower part of the window, over which the pages come into view. */
function OverPages(): Target {
    return DropAt("Bottom");
}

/**
 * Drags the second tab to each place, and checks that the highlighted area shows where its page lies after the
 * release. Hold presses the tab and moves on, and release lets it go.
 */
async function DockEverywhere(app: TestApp, hold: (...way: readonly Target[]) => Promise<void>,
    release: () => Promise<void>): Promise<void> {
    for (const place of _places) {
        await app.Step(`the area for ${place}`, () => hold(OverPages(), DropAt(place)), [Count(DropArea), 1]);
        await app.Detail(`it lies in the window at ${place}`, null,
            [LiesInWindow(DropArea), true]);
        const area = Need(DropArea).getBoundingClientRect();
        await app.Step(`the release at ${place}`, release, [Strip, `1 ${_marks[place]}`], [Count(DropArea), 0]);
        await app.Detail(`the page lies there at ${place}`, null, [() =>
            IsSameBox(area, PlaceInUse().getBoundingClientRect()), true]);
    }
}

/**
 * The tests of the drag of a tab. A test of the logic has no layout and gets no input of an engine, so it cannot show
 * over what the pointer is, and who gets it.
 */
export const TabDragTests: readonly ITest[] = [
    {
        Name: "a tab that the mouse drags to an edge shows its page where the area was",
        World: { Language: "de", Size: [1100, 700] },

        /** Docks the tab at each edge and brings it back to the middle. */
        async Run(app) {
            await app.Step("two tabs", () => app.Click(Plus), [Strip, "1 2*"]);
            await DockEverywhere(app, (...way) => app.Grab(Tab(2), ...way), () => app.Drop());
        },
    },
    {
        Name: "a tab docks also with large text in a contrast theme",
        World: { TextSize: 32, HasContrast: true },

        /** Docks the tab beside the other page and looks at the line of the area. */
        async Run(app) {
            await app.Step("two tabs", () => app.Click(Plus), [Strip, "1 2*"]);
            await app.Step("the area", () => app.Grab(Tab(2), OverPages(), DropAt("Left")), [Count(DropArea), 1]);
            await app.Detail("it has a line", null,
                [() => Number.parseFloat(getComputedStyle(Need(DropArea)).borderTopWidth) >= 2, true],
                [() => getComputedStyle(Need(DropArea)).borderTopStyle, "solid"]);
            await app.Step("the release docks", () => app.Drop(), [Strip, "1 2<*"], [Count(".page-place"), 2]);
        },
    },
    {
        Name: "a finger docks a tab",
        HasTouch: true,
        Engines: ["chromium"],
        World: { Size: [1000, 700] },

        /** Docks the tab at each edge with a finger. */
        async Run(app) {
            await app.Step("two tabs", () => app.Tap(Plus), [Strip, "1 2*"]);
            await DockEverywhere(app, (...way) => app.Touch(Tab(2), ...way), () => app.LiftFinger());
        },
    },
    {
        Name: "a tab docks in the smallest window of the desktop app, which then shows its page alone",
        World: { Size: LeastWindow, Host: "Windows" },

        /** Drags a tab over the pages, which scroll into view below several rows of tabs. */
        async Run(app) {
            await app.Step("five tabs", () => OpenTabs(app, 4),
                [Strip, "1 2 3 4 5*"]);
            await app.Step("the area covers the room for pages", () => app.Grab(Tab(1), OverPages(), DropAt("Right")),
                [Count(DropArea), 1]);
            await app.Detail("all of it", null, [() => IsSameBox(Need(DropArea).getBoundingClientRect(),
                Need(".page-area").getBoundingClientRect()), true]);
            await app.Step("the release docks", () => app.Drop(), [Strip, "1>* 2 3 4 5"], [Count(".page-place"), 1]);
        },
    },
    {
        Name: "a drag moves a tab in the strip and across its rows",
        World: { Size: [700, 600] },

        /** Moves tabs within a row, to another row and to the end. */
        async Run(app) {
            await app.Step("seven tabs", () => OpenTabs(app, 6), [Strip, "1 2 3 4 5 6 7*"]);
            await app.Step("the last tab goes to the start", () => app.Drag(Tab(7), StartOf(1)),
                [Strip, "7* 1 2 3 4 5 6"]);
            await app.Step("onto the plus it goes to the end", () => app.Drag(Tab(7), Plus),
                [Strip, "1 2 3 4 5 6 7*"]);
            await app.Step("behind its neighbor", () => app.Drag(Tab(1), EndOf(2)), [Strip, "2 1* 3 4 5 6 7"]);
        },
    },
    {
        Name: "a dragged tab stays at the pointer",
        World: { Size: [640, 600] },

        /** Holds a tab beside its place, one row lower and past the corner of the strip. */
        async Run(app) {
            await app.Step("seven tabs", () => OpenTabs(app, 6), [Strip, "1 2 3 4 5 6 7*"]);
            /** The box of the dragged tab. */
            function Dragged(): DOMRect {
                return Found(Tab(2), "the second tab").getBoundingClientRect();
            }

            const start = Dragged();

            /** Whether the dragged tab is that far from its place, or how far it is. */
            function IsAway(across: number, down: number): true | string {
                const { left, top } = Dragged();
                return IsNear(left - start.left, across) && IsNear(top - start.top, down)
                    || `${String(left - start.left)} across and ${String(top - start.top)} down`;
            }

            await app.Grab(Tab(2), () => app.By(46, 0));
            await app.Detail("beside its place", null, [() => IsAway(46, 0), true]);
            await app.Pull(() => app.By(0, 46));
            await app.Detail("one row lower", null, [() => IsAway(46, 46), true]);
            const strip = Need(".tab-strip").getBoundingClientRect();
            await app.Pull({ Left: Math.round(strip.right) - 1, Top: Math.round(strip.bottom) + 8 });
            await app.Detail("past the corner it stays in the strip", null, [() =>
                Contains(Need(".tab-strip").getBoundingClientRect(), Dragged()), true]);
            await app.Step("the release", () => app.Drop(), [Strip, "1 3 4 5 6 7 2*"]);
            await app.Detail("it lies in its place", null, [Count(".strip-entry[style]"), 0]);
        },
    },
    {
        Name: "Escape and a lost focus of the window give the drag of a tab up",

        /** Ends drags over the strip and over the pages without a release. */
        async Run(app) {
            await app.Step("three tabs", () => OpenTabs(app, 2), [Strip, "1 2 3*"]);
            await app.Step("the tab is first", () => app.Grab(Tab(3), StartOf(1)), [Strip, "3* 1 2"]);
            await app.Step("Escape puts it back", () => app.Press("Escape"), [Strip, "1 2 3*"]);
            await app.Pull(DropAt("Left"));
            await app.Drop();
            await Stays(Strip, "1 2 3*");
            await app.Step("the area shows", () => app.Grab(Tab(3), DropAt("Left")), [Count(DropArea), 1]);
            await app.Step("Escape takes it away", () => app.Press("Escape"), [Count(DropArea), 0]);
            await app.Drop();
            await Stays(Strip, "1 2 3*");
            await app.Step("a window without the focus", async () => {
                await app.Grab(Tab(3), DropAt("Left"));
                window.dispatchEvent(new FocusEvent("blur"));
            }, [Count(DropArea), 0]);
            await app.Drop();
            await Stays(Strip, "1 2 3*");
        },
    },
    {
        Name: "a drag whose pointer another program takes ends at once",
        Engines: ["chromium", "firefox"],

        /** Takes the capture of the pointer away in the middle of a drag. */
        async Run(app) {
            await app.Step("three tabs", () => OpenTabs(app, 2), [Strip, "1 2 3*"]);
            const list = Need("[role=tablist]");
            let pointer = -1;
            list.addEventListener("gotpointercapture", event => {
                pointer = event.pointerId;
            }, { once: true });
            await app.Grab(Tab(3), () => app.By(-10, 0), () => app.By(-10, 0));
            await app.Step("the strip holds the pointer", null, [() => list.hasPointerCapture(pointer), true]);
            list.releasePointerCapture(pointer);
            await app.Pull(StartOf(1), EndOf(1));
            await Stays(Strip, "1 2 3*");
            await app.Drop();
        },
    },
    {
        Name: "a drag of a tab clicks and marks nothing in the page below",

        /** Releases a tab over a button of the page. */
        async Run(app) {
            await app.Step("two tabs", () => app.Click(Plus), [Strip, "1 2*"], [Focus, Words("SearchPagesHint")]);
            await app.Step("a release over a button", () =>
                app.Drag(Tab(2), PageButton("SpawnEditor"), PageButton("RandomizerSettings")), [Count(DropArea), 0]);
            await Stays(() => TextOf(Tab(2)()), Words("NewTabPageName"));
            await app.Step("no text is marked", null, [() => String(getSelection()), ""],
                [Focus, Words("SearchPagesHint")]);
        },
    },
    {
        Name: "the wheel scrolls the window while a tab is dragged",
        World: { Size: LeastWindow },

        /** Turns the wheel in the middle of a drag, when rows of tabs fill the window. */
        async Run(app) {
            await app.Step("many tabs", async () => {
                await OpenTabs(app, 9);
                Need(".window").scrollTop = 0;
            }, [() => Need(".window").scrollTop, 0]);
            await app.Grab(Tab(1), () => app.By(10, 0));
            await app.Step("the wheel", () => app.Wheel(120), [() => Need(".window").scrollTop > 0, true]);
            await app.Press("Escape");
            await app.Drop();
        },
    },
    {
        Name: "a finger scrolls the window from a tab, and moves and docks the tab when it starts sideways",
        HasTouch: true,
        Engines: ["chromium"],
        World: { Size: LeastWindow },

        /** Swipes up from a tab, and then sideways. */
        async Run(app) {
            await app.Step("eight tabs", async () => {
                await OpenTabs(app, 7);
                Need(".window").scrollTop = 0;
            }, [() => Need(".window").scrollTop, 0]);
            await app.Touch(Tab(4));
            await app.Step("the window scrolls", () => app.PullFinger(() => app.By(0, -30), () => app.By(0, -30)),
                [() => Need(".window").scrollTop > 0, true]);
            await app.LiftFinger();
            await Stays(Strip, "1 2 3 4 5 6 7 8*");
            Need(".window").scrollTop = 0;

            /** The first move of a finger that starts sideways. */
            function Sideways(): IPoint {
                return app.By(24, 0);
            }

            await app.Step("a finger that starts sideways moves the tab", () =>
                app.Swipe(Tab(4), Sideways, StartOf(1)), [Strip, "4 1 2 3 5 6 7 8*"]);
            Need(".window").scrollTop = 0;
            await app.Step("and docks it", () => app.Swipe(Tab(4), Sideways, OverPages(), DropAt("Left")),
                [Strip, "4<* 1 2 3 5 6 7 8"]);
        },
    },
    {
        Name: "a tab that leaves the middle leaves another page there",

        /** Docks the only tab. */
        async Run(app) {
            await app.Step("the only tab docks", () => app.Drag(Tab(1), OverPages(), At("Right")),
                [Strip, "1>* 2"], [Pages, "1:7,0,3,10 2:0,0,7,10"]);
            await app.Step("both pages show the search", null, [Count(".search-box"), 2],
                [() => IsShown(PlaceInUse()), true]);
        },
    },
];