import type { IPoint } from "../../../../PalworldRandomizer.DomRenderer/UI/Shared/IPoint.ts";
import { Contains, Hits, IsNear, Overlap } from "../page/Boxes.ts";
import { IsReadable } from "../page/Colors.ts";
import { FingerFaults } from "../page/FingerFaults.ts";
import { Found } from "../page/Found.ts";
import type { ITest } from "../page/ITest.ts";
import {
    CloseOf, Count, CutTitles, EmptyStrip, Focus, Named, Need, NeedAs, Plus, Shown, StartOf, Strip, Tab, TextOf, UndoOf,
} from "../page/Looks.ts";
import { OpenTabs } from "../page/OpenTabs.ts";
import { Middle } from "../page/Points.ts";
import type { TestApp } from "../page/TestApp.ts";
import { Words } from "../page/Texts.ts";
import { Stays } from "../page/Waiting.ts";

/** The milliseconds for which a closed tab can come back. */
const _undoTime = 30_000;

/** The boxes of the entries of the strip. */
function Entries(): readonly DOMRect[] {
    return Shown(".strip-entry").map(entry => entry.getBoundingClientRect());
}

/** Whether each entry follows the one before it, in the same row or at the start of a lower one. */
function IsInOrder(): boolean | string {
    const entries = Entries();
    const { left } = Need(".tab-strip").getBoundingClientRect();
    return entries.slice(1).every((entry, index) => {
        const before = entries[index];
        return before !== undefined && (IsNear(entry.top, before.top) ? IsNear(entry.left, before.right)
            : entry.top >= before.bottom - 1 && IsNear(entry.left, left));
    }) || entries.map(entry => `${entry.left.toFixed(1)} ${entry.top.toFixed(1)}`).join(", ");
}

/** The number of rows of the strip. */
function RowCount(): number {
    return new Set(Entries().map(entry => Math.round(entry.top))).size;
}

/** What an entry covers although it has to leave it free: the icon, the controls at the end and the window buttons. */
function Covered(): string {
    return Shown(".app-icon, .strip-end, .window-buttons, .move-area")
        .filter(part => Entries().some(entry => Overlap(entry, part.getBoundingClientRect())))
        .map(part => part.className).join(", ");
}

/** The entries that do not lie whole in the strip. */
function CutEntries(): number {
    const strip = Need(".tab-strip").getBoundingClientRect();
    return Entries().filter(entry => entry.width === 0 || !Contains(strip, entry)).length;
}

/** Adds the number of tabs. */
async function AddTabs(app: TestApp, count: number): Promise<void> {
    for (let added = 0; added < count; added++) {
        await app.Click(Plus);
    }
}

/** The place in the tab right beside its X, which only a finger takes for the X. */
function BesideX(id: number): IPoint {
    const { Left: left, Top: top } = Middle(Found(CloseOf(id), `the X of the tab ${String(id)}`));
    return { Left: left - 15, Top: top };
}

/**
 * The tests of the tab strip with the mouse and a finger. A test of the logic has no layout, so it cannot show which
 * row holds a tab, what a click at a place hits, and where the focus goes with a click.
 */
export const StripTests: readonly ITest[] = [
    {
        Name: "the plus opens one new tab",

        /** Clicks the plus once and twice in a row. */
        async Run(app) {
            await app.Step("the app starts with one tab, whose search box has the focus", null, [Strip, "1*"],
                [Focus, Words("SearchPagesHint")]);
            await app.Step("a click", () => app.Click(Plus), [Strip, "1 2*"], [Focus, Words("SearchPagesHint")]);
            await app.Step("a double click", () => app.DoubleClick(Plus), [Strip, "1 2 3*"]);
            await Stays(Strip, "1 2 3*");
        },
    },
    {
        Name: "a closed tab comes back at its place within 30 seconds",
        World: { Language: "de" },

        /** Closes tabs by the X and the middle button and brings them back. */
        async Run(app) {
            await app.Step("three tabs", () => AddTabs(app, 2), [Strip, "1 2 3*"]);
            await app.Step("the X closes a tab", () => app.Click(CloseOf(2)), [Strip, "1 x2 3*"],
                [() => TextOf(UndoOf(2)()), Words("UndoClosedTab")]);
            await app.Detail("its Undo is readable under the pointer", () => app.Hover(UndoOf(2)),
                [() => IsReadable(Found(UndoOf(2), "the Undo")), true]);
            await app.Step("Undo brings it back into use", () => app.Click(UndoOf(2)), [Strip, "1 2* 3"]);
            await app.Step("a click beside the X selects the tab", () => app.Click(() => BesideX(3)),
                [Strip, "1 2 3*"]);
            await app.Step("the second tab again", () => app.Click(Tab(2)), [Strip, "1 2* 3"]);
            await app.Step("the middle button closes the first one", () => app.Click(Tab(1), { Button: "middle" }),
                [Strip, "x1 2* 3"]);
            app.Clock.Pass(_undoTime - 1);
            await Stays(Strip, "x1 2* 3");
            await app.Step("Undo goes after 30 seconds", () => {
                app.Clock.Pass(1);
            }, [Strip, "2* 3"]);
        },
    },
    {
        Name: "a double click on the X or on Undo acts on one tab alone",
        World: { Size: [900, 600] },

        /** Clicks twice where the first click puts something else under the pointer. */
        async Run(app) {
            await app.Step("four tabs", () => AddTabs(app, 3), [Strip, "1 2 3 4*"]);
            await app.DoubleClick(CloseOf(2));
            await Stays(Strip, "1 x2 3 4*");
            await app.Step("the Undo goes", () => {
                app.Clock.Pass(_undoTime);
            }, [Strip, "1 3 4*"]);
            await app.DoubleClick(CloseOf(1));
            await Stays(Strip, "x1 3 4*");
            await app.DoubleClick(UndoOf(1));
            await Stays(Strip, "1* 3 4");
        },
    },
    {
        Name: "many tabs wrap into rows, and nothing is cut or covered",
        World: { Size: [640, 700], TextSize: 20 },

        /** Fills the strip and closes a tab in its middle. */
        async Run(app) {
            /** The height of the pages. */
            function PageHeight(): number {
                return Math.round(Need(".page-area").getBoundingClientRect().height);
            }

            const full = PageHeight();
            await app.Step("ten tabs", () => AddTabs(app, 9), [Count("[role=tab]"), 10]);
            await app.Step("they are all in reach and leave the controls of the strip free", null,
                [() => FingerFaults(".tab-strip"), ""], [Covered, ""]);
            await app.Detail("they fill rows in their order", null, [() => RowCount() > 1, true], [IsInOrder, true],
                [CutEntries, 0], [() => PageHeight() < full, true]);
            await app.Detail("the plus follows the last tab", null,
                [() => IsNear(Plus().getBoundingClientRect().left, Entries().at(-2)?.right ?? 0), true]);
            await app.Detail("each tab has a symbol and room for its title", null,
                [Count(".tab .symbol"), 10], [CutTitles, ""]);
            await app.Detail("the strip has no scroll bar and no tooltip", null,
                [() => Need(".tab-strip").scrollWidth <= Need(".tab-strip").clientWidth, true],
                [Count("[title], .tab-strip svg title"), 0]);
            await app.Step("a tab closes in the middle", () => app.Click(CloseOf(5)),
                [Strip, "1 2 3 4 x5 6 7 8 9 10*"]);
            await app.Detail("the others move up", null, [IsInOrder, true], [CutEntries, 0]);
            await app.Step("a click selects a tab in the first row", () => app.Click(Tab(1)),
                [Strip, "1* 2 3 4 x5 6 7 8 9 10"]);
        },
    },
    {
        Name: "a click at the upper edge of the window hits the tab there",

        /** Clicks in the first row of pixels. */
        async Run(app) {
            /** The place on the top edge of the window above the tab. */
            function TopOf(id: number): IPoint {
                return { Left: Middle(Found(Tab(id), `the tab ${String(id)}`)).Left, Top: 1 };
            }

            await app.Step("two tabs", () => app.Click(Plus), [Strip, "1 2*"]);
            await app.Step("the first tab", () => app.Click(TopOf(1)), [Strip, "1* 2"]);
            await app.Step("a drag along the top edge", () => {
                const end = Found(Tab(2), "the second tab").getBoundingClientRect().right - 4;
                return app.Drag(TopOf(1), { Left: end, Top: 1 });
            }, [Strip, "2 1*"]);
            await app.Step("the plus", () => app.Click({ Left: Middle(Plus()).Left, Top: 1 }), [Strip, "2 1 3*"]);
        },
    },
    // The buttons lie at another end of the first row on each system.
    ...(["Windows", "Mac"] as const).map((system): ITest => ({
        Name: `the tabs leave the window buttons free (${system})`,
        World: { Size: [900, 600], Host: system },

        /** Adds tabs and makes the window so small that the first row has room for one tab or for none. */
        async Run(app) {
            await app.Step("eight tabs", () => AddTabs(app, 7), [Count("[role=tab]"), 8]);

            for (const [width, most] of [[900, 8], [490, 1], [360, 0]] as const) {
                await app.Step(`a window ${String(width)} pixels wide`, () => app.Resize(width, 600), [Covered, ""],
                    [() => FingerFaults(".tab-strip"), ""]);
                await app.Detail(`the rows of a window ${String(width)} pixels wide`, null, [CutEntries, 0],
                    [IsInOrder, true],
                    [() => Entries().filter(entry => entry.top < 20).length <= most, true]);
            }
        },
    })),
    {
        Name: "a click in the strip leaves the focus in the page",

        /** Uses the strip by the mouse while the search box has the focus. */
        async Run(app) {
            const box = Words("SearchPagesHint");
            await app.Step("two tabs", () => app.Click(Plus), [Strip, "1 2*"], [Focus, box]);
            await app.Step("a click on the selected tab", () => app.Click(Tab(2)), [Focus, box]);
            await app.Step("a drag of it", () => app.Drag(Tab(2), StartOf(1)), [Strip, "2* 1"], [Focus, box]);
            await app.Step("the X of the other tab", () => app.Click(CloseOf(1)), [Strip, "2* x1"], [Focus, box]);
            await app.Step("the X that has the focus itself", async () => {
                await app.Click(Plus);
                CloseOf(2)()?.focus();
                await app.Click(CloseOf(2));
            }, [() => Need(".page").contains(document.activeElement), true]);
        },
    },
    {
        Name: "a finger hits the X of a tab also beside it",
        HasTouch: true,
        World: { Size: [600, 800] },

        /** Taps beside the X. */
        async Run(app) {
            await app.Step("two tabs", () => app.Tap(Plus), [Strip, "1 2*"]);
            await app.Step("the area of the X reaches there", null,
                [() => Hits(Found(CloseOf(1), "the X"), BesideX(1)), true]);
            await app.Step("a tap", () => app.Tap(BesideX(1)), [Strip, "x1 2*"]);
            await app.Step("a tap on Undo", async () => {
                await app.Tap(EmptyStrip);
                await app.Tap(UndoOf(1));
            }, [Strip, "1* 2"]);
        },
    },
    {
        Name: "a double tap closes one tab alone",
        HasTouch: true,
        Engines: ["chromium"],
        World: { Size: [900, 600] },

        /** Taps twice in a row, which only Chromium counts, and once more after a tap elsewhere. */
        async Run(app) {
            await app.Step("three tabs", () => OpenTabs(app, 2), [Strip, "1 2 3*"]);
            await app.DoubleTap(CloseOf(1), Strip, "x1 2 3*");
            await Stays(Strip, "x1 2 3*");
            await app.Step("a later tap acts again", async () => {
                await app.Tap(EmptyStrip);
                await app.Tap(UndoOf(1));
            }, [Strip, "1* 2 3"]);
        },
    },
    {
        Name: "the first row shows the icon, the language and the settings of the app",

        /** Looks at the ends of the first row. */
        async Run(app) {
            await app.Detail("the icon stands before the first tab in full detail", null,
                [() => NeedAs(HTMLImageElement, ".app-icon").naturalWidth, 256],
                [() => Need(".app-icon").getBoundingClientRect().right <= (Entries()[0]?.left ?? 0), true]);
            await app.Detail("both buttons stand at the right end", null, [() => {
                const { right } = Need(".tab-strip").getBoundingClientRect();
                return IsNear(Need(".strip-end").getBoundingClientRect().right, right);
            }, true]);
            await app.Step("the settings open in a tab of their own", () => app.Click(Named(Words("SettingsPageName"))),
                [Strip, "1 2*"], [() => TextOf(Tab(2)()), Words("SettingsPageName")]);
        },
    },
];