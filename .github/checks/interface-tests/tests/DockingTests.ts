import { LiesInWindow } from "../page/Boxes.ts";
import { Background, Contrast, LineContrast } from "../page/Colors.ts";
import { Found } from "../page/Found.ts";
import type { ITest } from "../page/ITest.ts";
import {
    At, Count, Focus, LinedTabs, MenuRow, Need, Pages, PlaceInUse, Plus, Shown, Strip, Tab,
} from "../page/Looks.ts";
import { OpenTabs } from "../page/OpenTabs.ts";
import { Pick } from "../page/TabMenu.ts";
import { TabTo } from "../page/TabTo.ts";
import { Words } from "../page/Texts.ts";
import { Stays, Still } from "../page/Waiting.ts";

/** The most presses of Tab that lead from a tab to the search box of its page. */
const _mostTabs = 12;

/** A look for the search box of the page of the tab. */
function SearchBoxOf(id: number): () => HTMLInputElement | null {
    return () => document.querySelector(`[aria-labelledby="tab-${String(id)}"] .search-box`);
}

/** What does not stand out from what lies beside it: the line of the page in use, or the mark of the docked tab. */
function FaintMarks(): string {
    const pages = Shown(".page-place");
    const used = getComputedStyle(PlaceInUse()).borderTopColor;
    const others = pages.filter(page => page.dataset.inUse !== "true")
        .map(page => getComputedStyle(page).borderTopColor);
    const mark = Need(".docked-mark");
    const contrasts = [...others, Background(Need(".window"))].map(color => Contrast(used, color));
    return [Math.min(...contrasts) >= LineContrast ? "" : `the line of the page in use: ${contrasts.join(", ")}`,
        Contrast(getComputedStyle(mark).borderLeftColor, Background(mark)) >= LineContrast ? "" : "the mark of the tab",
    ].filter(text => text !== "").join("; ");
}

/**
 * The tests of the docked tabs. A test of the logic has no layout, so it cannot show which pages lie where, and which
 * one a small window leaves out.
 */
export const DockingTests: readonly ITest[] = [
    {
        Name: "the menu of a tab docks it at each edge and brings it back",

        /** Docks the first of three tabs by the rows. */
        async Run(app) {
            await app.Step("three tabs", () => OpenTabs(app, 2), [Strip, "1 2 3*"]);
            await app.Step("left", () => Pick(app, 1, "DockTabLeft"), [Strip, "1< 2 3*"],
                [Pages, "1:0,0,3,10 3:3,0,7,10"]);
            await app.Step("top", () => Pick(app, 1, "DockTabTop"), [Strip, "1^ 2 3*"],
                [Pages, "1:0,0,10,3 3:0,3,10,7"]);
            await app.Step("right", () => Pick(app, 1, "DockTabRight"), [Strip, "1> 2 3*"],
                [Pages, "1:7,0,3,10 3:0,0,7,10"]);
            await app.Step("bottom", () => Pick(app, 1, "DockTabBottom"), [Strip, "1v 2 3*"],
                [Pages, "1:0,7,10,3 3:0,0,10,7"]);
            await app.Step("a click takes the docked page in use", () => app.Click(SearchBoxOf(1)), [Strip, "1v* 2 3"],
                [() => document.activeElement === SearchBoxOf(1)(), true]);
            await app.Step("the other page again", () => app.Click(SearchBoxOf(3)), [Strip, "1v 2 3*"]);
            await app.Step("back to the middle", () => Pick(app, 1, "UndockTab"), [Strip, "1* 2 3"],
                [Pages, "1:0,0,10,10"]);
        },
    },
    {
        Name: "the keyboard alone docks a tab, goes into its page and brings it back",
        World: { HasContrast: true, Size: [1000, 760], System: "Mac" },

        /** Docks the first tab with the menu and walks to its search box. */
        async Run(app) {
            await app.Step("two tabs", () => app.Press("Meta+KeyT"), [Strip, "1 2*"]);
            await app.Step("the first tab", async () => {
                Tab(2)()?.focus();
                await app.Press("ArrowLeft");
            }, [Focus, "tab-1"]);
            await app.Step("left by the menu", async () => {
                await app.PressMenuKey();
                await app.Press("ArrowDownx5");
            }, [Focus, Words("DockTabLeftRowName")]);
            await app.Step("Enter", () => app.Press("Enter"), [Strip, "1< 2*"], [Focus, "tab-1"]);
            await app.Step("Enter on the tab takes its page in use", () => app.Press("Enter"), [Strip, "1<* 2"]);
            await app.Step("Tab goes on into the page", () => TabTo(app, SearchBoxOf(1), _mostTabs),
                [() => document.activeElement === SearchBoxOf(1)(), true], [Strip, "1<* 2"]);
            await app.Step("the menu brings it back", async () => {
                Tab(1)()?.focus();
                await app.PressMenuKey();
                await app.Press("ArrowDownx9 Enter");
            }, [Strip, "1* 2"], [Focus, "tab-1"]);
        },
    },
    // A contrast theme takes the shadow and the backgrounds away, which mark the tab and the page without one.
    ...([false, true] as const).map((hasContrast): ITest => ({
        Name: `the eye finds the docked tab and the page in use${hasContrast ? " in a contrast theme" : ""}`,
        World: { HasContrast: hasContrast },

        /** Compares the colors of the marks with what lies beside them. */
        async Run(app) {
            await app.Step("a docked tab", async () => {
                await OpenTabs(app, 1);
                await Pick(app, 1, "DockTabLeft");
            }, [Strip, "1< 2*"]);
            await app.Step("the selected tab alone has a line", null, [LinedTabs, "2"]);
            await app.Detail("the marks stand out", null, [FaintMarks, ""]);
        },
    })),
    {
        Name: "a small window shows the page in use alone and gives the arrangement back when it grows",
        World: { TextSize: 20 },

        /** Makes the window small and large around two docked tabs. */
        async Run(app) {
            await app.Step("two docked tabs", async () => {
                await OpenTabs(app, 2);
                await Pick(app, 1, "DockTabLeft");
                await Pick(app, 2, "DockTabBottom");
            }, [Strip, "1< 2v 3*"], [Count(".page-place"), 3]);
            const before = Pages();
            await app.Step("a small window", () => app.Resize(420, 500), [Pages, "3:0,0,10,10"]);
            await app.Step("a tab shows its page alone", () => app.Click(Tab(1)), [Strip, "1<* 2v 3"],
                [Pages, "1:0,0,10,10"]);
            await app.Step("it can go back to the middle there", () => Pick(app, 1, "UndockTab"), [Strip, "1* 2v 3"],
                [Pages, "1:0,0,10,10"]);
            await app.Step("and dock again", () => Pick(app, 1, "DockTabLeft"), [Strip, "1<* 2v 3"]);
            await app.Step("the window grows", () => app.Resize(1280, 800), [Count(".page-place"), 3],
                [() => Pages().includes("1:0,"), true]);
            await app.Step("the arrangement is whole", () => app.Click(Tab(3)), [Strip, "1< 2v 3*"],
                [() => Pages().split(" ").length, before.split(" ").length]);
        },
    },
    {
        Name: "the shortcuts and the X act on the page in use of two that show",

        /** Uses the keys in a docked page. */
        async Run(app) {
            await app.Step("a tab at the right", async () => {
                await OpenTabs(app, 1);
                await app.Drag(Tab(2), At("Right"));
            }, [Strip, "1 2>*"]);
            await app.Step("typing goes into the page in use", async () => {
                await app.Click(SearchBoxOf(1));
                await app.Type("edit");
            }, [() => `${SearchBoxOf(1)()?.value ?? ""}|${SearchBoxOf(2)()?.value ?? ""}`, "edit|"]);
            await app.Step("a shortcut goes to the other page", () => app.Press("Control+Tab"), [Strip, "1 2>*"]);
            await app.Step("a shortcut closes it", () => app.Press("Control+KeyW"), [Strip, "1* x2"]);
        },
    },
    {
        Name: "a finger docks a tab by the menu and scrolls the menu",
        HasTouch: true,
        Engines: ["chromium"],
        World: { Size: [400, 320], TextSize: 20 },

        /** Opens the menu as a long press does, scrolls it and taps a row. */
        async Run(app) {
            await app.Step("two tabs", () => app.Tap(Plus), [Strip, "1 2*"]);
            await app.Step("a long press", () => {
                const tab = Found(Tab(1), "the first tab");
                tab.scrollIntoView({ block: "nearest" });
                const { left, top } = tab.getBoundingClientRect();
                tab.dispatchEvent(new PointerEvent("contextmenu", {
                    bubbles: true, cancelable: true, pointerType: "touch", clientX: left + 9, clientY: top + 9,
                }));
            }, [Count(".pop-up"), 1]);
            await app.Detail("the menu lies in the window", null,
                [LiesInWindow(".pop-up"), true]);
            await app.Step("the finger scrolls the menu", async () => {
                await app.Touch({ Left: 100, Top: 200 });
                await app.PullFinger(() => app.By(0, -60), () => app.By(0, -60));
                await app.LiftFinger();
                await Still(() => Need(".pop-up").scrollTop);
            }, [() => Need(".pop-up").scrollTop > 0, true]);
            await app.Step("a tap on a row", () => app.Tap(MenuRow("DockTabBottomRowName")), [Strip, "1v 2*"]);
            await app.Step("a tap on the tab shows its page", () => app.Tap(Tab(1)), [Strip, "1v* 2"],
                [Pages, "1:0,0,10,10"]);
            await Stays(Strip, "1v* 2");
        },
    },
];