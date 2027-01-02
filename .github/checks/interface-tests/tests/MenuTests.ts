import type { IPoint } from "../../../../PalworldRandomizer.DomRenderer/UI/Shared/IPoint.ts";
import { Contains, Hits, IsNear } from "../page/Boxes.ts";
import { Found } from "../page/Found.ts";
import type { ITest } from "../page/ITest.ts";
import { LeastWindow } from "../page/LeastWindow.ts";
import {
    Count, EmptyStrip, Focus, HasRing, MenuRow, Need, One, Plus, RowList, Rows, Shown, Strip, Tab, UndoOf,
} from "../page/Looks.ts";
import { OpenTabs } from "../page/OpenTabs.ts";
import { Middle } from "../page/Points.ts";
import { Pick } from "../page/TabMenu.ts";
import { Words } from "../page/Texts.ts";
import { Stays } from "../page/Waiting.ts";

/** The open menu. */
const _menu = ".pop-up";

/** How far the menu lies from the pointer that opened it. */
function MenuShift({ Left: left, Top: top }: IPoint): string {
    const menu = Need(_menu).getBoundingClientRect();
    return IsNear(menu.left, left) && IsNear(menu.top, top)
        ? "none" : `${String(menu.left - left)}, ${String(menu.top - top)}`;
}

/** Whether the tab shows that its menu is open. */
function HasOpenMenu(id: number): boolean {
    return Found(Tab(id), `the tab ${String(id)}`).closest(".strip-entry[data-menu-open]") !== null;
}

/** The middle of the tab. */
function PlaceOf(id: number): IPoint {
    return Middle(Found(Tab(id), `the tab ${String(id)}`));
}

/**
 * The tests of the menu of the tab strip. A test of the logic opens no popover of an engine, so it cannot show where
 * the menu lies, which key goes to it, and whether it scrolls.
 */
export const MenuTests: readonly ITest[] = [
    {
        Name: "a right click on a tab opens the menu of the app at the pointer",

        /** Opens the menus of two tabs, one after the other. */
        async Run(app) {
            await app.Step("three tabs", () => OpenTabs(app, 2), [Strip, "1 2 3*"],
                [Focus, Words("SearchPagesHint")]);
            await app.Step("the menu instead of that of the browser", () =>
                app.Canceled("contextmenu", () => app.OpenMenu(Tab(1))), [Count(_menu), 1],
            [() => HasOpenMenu(1), true]);
            await app.Detail("it lies at the pointer and marks no row", null, [() => MenuShift(PlaceOf(1)), "none"],
                [HasRing, false]);
            await app.Step("Down marks the first row", () => app.Press("ArrowDown"), [Focus, Words("NewTabButtonName")],
                [HasRing, true]);
            await app.Step("the menu of another tab takes its place", () => app.OpenMenu(Tab(3)), [Count(_menu), 1],
                [() => HasOpenMenu(3), true]);
            await app.Detail("it lies at the pointer too", null, [() => MenuShift(PlaceOf(3)), "none"]);
            await app.Step("Up marks the last row", () => app.Press("ArrowUp"),
                [Focus, Words("ReopenClosedTabRowName")], [HasRing, true]);
            await app.Step("Escape gives the focus back", () => app.Press("Escape"), [Count(_menu), 0],
                [Focus, Words("SearchPagesHint")], [Count("[data-menu-open]"), 0]);
            await app.Step("a click elsewhere closes the menu", async () => {
                await app.OpenMenu(Tab(1));
                await app.Click(One(".page-area"));
            }, [Count(_menu), 0]);
        },
    },
    {
        Name: "the menu of a tab moves, closes and brings back tabs",
        World: { Language: "de" },

        /** Uses the rows of the menu. */
        async Run(app) {
            await app.Step("three tabs", () => OpenTabs(app, 2), [Strip, "1 2 3*"]);
            await app.Step("the rows of the first tab", () => app.OpenMenu(Tab(1)), [Rows, RowList(
                "NewTabButton -MoveTabLeftRow MoveTabRightRow -MoveTabToStartRow MoveTabToEndRow DockTabLeftRow "
                + "DockTabRightRow DockTabTopRow DockTabBottomRow -UndockTabRow CloseTabButton CloseOtherTabsRow "
                + "CloseTabsToTheRightRow -ReopenClosedTabRow")]);
            await app.Click(MenuRow("MoveTabLeftRowName"));
            await Stays(Strip, "1 2 3*");
            await app.Step("a dimmed row leaves the menu open", null, [Count(_menu), 1]);
            await app.Step("to the end", () => app.Click(MenuRow("MoveTabToEndRowName")), [Strip, "2 3* 1"],
                [Count(_menu), 0]);
            await app.Step("to the left", () => Pick(app, 1, "MoveTabLeft"), [Strip, "2 1 3*"]);
            await app.Step("to the start", () => Pick(app, 3, "MoveTabToStart"), [Strip, "3* 2 1"]);
            await app.Step("to the right", () => Pick(app, 3, "MoveTabRight"), [Strip, "2 3* 1"]);
            await app.Step("the tabs to the right close", () => Pick(app, 3, "CloseTabsToTheRight"),
                [Strip, "2 3* x1"]);
            await app.Step("the tab comes back by the menu beside the tabs", async () => {
                await app.OpenMenu(EmptyStrip);
                await app.Click(MenuRow("ReopenClosedTabRowName"));
            }, [Strip, "2 3 1*"]);
            await app.Step("the other tabs close", () => Pick(app, 3, "CloseOtherTabs"), [Strip, "x2 3* x1"]);
            await app.Step("the menu of an Undo has one row", () => app.OpenMenu(UndoOf(2)),
                [Rows, RowList("ReopenClosedTabRow")]);
            await app.Step("which brings that tab back", () => app.Click(MenuRow("ReopenClosedTabRowName")),
                [Strip, "2* 3 x1"]);
        },
    },
    {
        Name: "the keyboard opens the menu of a tab and gives the focus back to it",
        Engines: ["chromium"],
        World: { TextSize: 20 },

        /** Opens the menu with the key for it, which only Chromium takes from its driver, and closes it. */
        async Run(app) {
            await app.Step("the menu with its first row marked", async () => {
                Tab(1)()?.focus();
                await app.PressMenuKey();
            }, [Focus, Words("NewTabButtonName")], [HasRing, true]);
            await app.Detail("the menu lies at the tab", null, [() => {
                const { left, top } = Need(_menu).getBoundingClientRect();
                const tab = Found(Tab(1), "the first tab").getBoundingClientRect();
                return left >= tab.left - 1 && left <= tab.right && top >= tab.top && top <= tab.bottom + 1;
            }, true]);
            await app.Step("Escape", () => app.Press("Escape"), [Count(_menu), 0], [Focus, "tab-1"], [HasRing, true]);
            await app.Step("a pick by Enter keeps the focus on the tab", async () => {
                await app.PressMenuKey();
                await app.Press("ArrowDownx8 Enter");
            }, [Strip, "1v* 2"], [Focus, "tab-1"]);
        },
    },
    {
        Name: "the menu of a tab fits into a small window and scrolls there",
        World: { Size: LeastWindow, HasContrast: true },

        /** Opens the menu and reaches each row by the keys and the wheel. */
        async Run(app) {
            await app.OpenMenu(Tab(1));

            /** Whether the menu lies in the window, without the tolerance of LiesInWindow. */
            function IsInside(): boolean {
                const { left, top, right, bottom } = Need(_menu).getBoundingClientRect();
                return left >= 0 && top >= 0 && right <= innerWidth && bottom <= innerHeight;
            }

            await app.Step("it is higher than the window", null,
                [() => Need(_menu).scrollHeight > Need(_menu).clientHeight, true]);
            await app.Detail("it lies in the window", null, [IsInside, true]);
            const rows = Shown(`${_menu} .pop-up-row`);

            for (const row of rows) {
                await app.Step(`the key reaches "${row.textContent}"`, () => app.Press("ArrowDown"),
                    [() => document.activeElement === row, true], [() => Hits(row, Middle(row)), true]);
                await app.Detail("the row shows whole", null, [() =>
                    Contains(Need(_menu).getBoundingClientRect(), row.getBoundingClientRect()), true]);
            }

            await app.Step("the wheel goes up", () => app.Scroll(One(_menu), -2_000),
                [() => Math.round(Need(_menu).scrollTop), 0]);
        },
    },
    {
        Name: "the menu beside the tabs has the buttons of the window",
        World: { Host: "Windows" },

        /** Uses the rows for the window. */
        async Run(app) {
            const rows = "NewTabButton -ReopenClosedTabRow MinimizeButton MaximizeButton CloseWindowRow";
            await app.Step("the rows", () => app.OpenMenu(EmptyStrip), [Rows, RowList(rows)],
                [() => Need(_menu).textContent.includes("Ctrl+T"), true]);
            await app.Step("minimize", () => app.Click(MenuRow("MinimizeButtonName")),
                [() => app.Host.Window.Asked.at(-1), "Minimize"]);
            await app.Step("the menu of the plus has no row for the window", async () => {
                app.Host.Window.SetMaximized(true);
                await app.OpenMenu(Plus);
            }, [Rows, RowList("NewTabButton -ReopenClosedTabRow")]);
            await app.Step("the menu beside the tabs offers a maximized window to go back", async () => {
                await app.Press("Escape");
                await app.OpenMenu(EmptyStrip);
            }, [Rows, RowList(rows.replace("Maximize", "Restore"))]);
            await app.Step("close", () => app.Click(MenuRow("CloseWindowRowName")),
                [() => app.Host.Window.Asked.at(-1), "Close"]);
        },
    },
];