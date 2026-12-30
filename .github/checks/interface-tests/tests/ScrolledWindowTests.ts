import { Contains, IsNear, WindowBox } from "../page/Boxes.ts";
import { FingerFaults } from "../page/FingerFaults.ts";
import type { ITest } from "../page/ITest.ts";
import { LeastWindow } from "../page/LeastWindow.ts";
import {
    Button, CloseOf, Count, InPage, Named, Need, Page, Plus, ScrollPlace, Shown, Strip, Tab, UndoOf,
} from "../page/Looks.ts";
import { Middle } from "../page/Points.ts";
import type { TestApp } from "../page/TestApp.ts";
import { Words } from "../page/Texts.ts";
import { Rest, See, Still } from "../page/Waiting.ts";

/** The number of tabs that fill more rows than the least window has room for. */
const _manyTabs = 40;

/** How far the tests scroll the window so that a part of the tabs is still in view, in pixels. */
const _scrolled = 60;

/** How far they scroll it so that the buttons at the end of the first row are still in view. */
const _slightlyScrolled = 10;

/** The most presses of a key that scroll first the page and then the window to their end. */
const _mostPresses = 12;

/** How far the window scrolled down. */
function Down(): number {
    return Math.round(Need(".window").scrollTop);
}

/** Whether the window shows the whole content and the status bar at its bottom, once it scrolled to its end. */
function ShowsPage(): boolean | string {
    const { scrollTop, scrollHeight, clientHeight } = Need(".window");
    const [content, bar] = [Need(".content"), Need(".status-bar")].map(part => part.getBoundingClientRect());
    return content !== undefined && bar !== undefined && content.top >= 0 && IsNear(bar.bottom, innerHeight)
        && scrollTop >= scrollHeight - clientHeight - 1 || `${String(scrollTop)} of ${String(scrollHeight)}`;
}

/** Scrolls the window to the place. */
async function ScrollTo(place: number): Promise<void> {
    Need(".window").scrollTop = place;
    await Rest();
}

/** Opens as many tabs as fill more rows than the window has room for. */
async function FillWindow(app: TestApp): Promise<void> {
    await app.Step("many tabs", () => app.Press(Array.from({ length: _manyTabs }, () => "Control+KeyT").join(" ")),
        [Count("[role=tab]"), _manyTabs + 1]);
}

/** The number of the first tab that lies whole in the lower half of the window. */
function LowerTab(): number {
    const tab = Shown("[role=tab]").find(one => {
        const { top, bottom } = one.getBoundingClientRect();
        return top > innerHeight / 2 && bottom <= innerHeight;
    });
    return Number(tab?.id.slice("tab-".length));
}

/**
 * The tests of a window with more rows of tabs than it has room for. A test of the logic scrolls nothing, so it cannot
 * show which part of the window the user sees.
 */
export const ScrolledWindowTests: readonly ITest[] = [
    {
        Name: "the page keeps its room under many rows of tabs, and the wheel and the keys scroll the window to it",
        World: { Size: LeastWindow },

        /** Scrolls the window by each means. */
        async Run(app) {
            await app.Step("a window with one tab does not scroll", null,
                [() => Need(".window").scrollHeight <= Need(".window").clientHeight, true], [ShowsPage, true]);
            await FillWindow(app);
            await app.Step("the page has room for the search and a button", null, [() =>
                [InPage(".search-box")(), InPage(".page-button")()].every(part => part !== null
                    && Contains(Page().getBoundingClientRect(), part.getBoundingClientRect())), true]);
            await ScrollTo(0);
            await app.Step("the wheel", async () => {
                for (let turned = 0; turned < _mostPresses && ShowsPage() !== true; turned++) {
                    await app.Scroll({ Left: 200, Top: 180 }, 1_000);
                    await Rest();
                }
            }, [ShowsPage, true], [() => Need(".tab-strip").scrollHeight <= Need(".tab-strip").clientHeight, true]);
            Page().focus();

            for (const [key, look] of [["PageUp", () => Down() === 0 || Down()], ["PageDown", ShowsPage]] as const) {
                await app.Step(key, async () => {
                    for (let pressed = 0; pressed < _mostPresses && look() !== true; pressed++) {
                        await app.Press(key);

                        // A press during the scrolling of the page before it would go to the page as well.
                        await Still(() => `${String(Down())} ${String(ScrollPlace())}`);
                    }
                }, [look, true]);
            }
        },
    },
    {
        Name: "in a scrolled window a press on a tab moves nothing, and a shortcut shows the page of its tab",
        World: { Size: LeastWindow },

        /** Selects, closes and opens tabs from both ends of the window. */
        async Run(app) {
            await FillWindow(app);
            await ScrollTo(_scrolled);
            const id = LowerTab();

            for (const [name, target] of [["a tab", Tab(id)], ["its X", CloseOf(id)], ["its Undo", UndoOf(id)]] as
                const) {
                await app.Step(name, () => app.Click(target), [Down, _scrolled]);
            }

            for (const [key, selected] of [["Control+Digit1", 1], ["Control+Digit1", 1], ["Control+Tab", 2],
                ["Control+KeyW", 3], ["Control+Shift+KeyT", 2], ["Control+KeyT", _manyTabs + 2]] as const) {
                await ScrollTo(0);
                await app.Step(key, () => app.Press(key), [() => Strip().includes(`${String(selected)}*`), true],
                    [ShowsPage, true]);
            }

            await ScrollTo(0);
            await app.Step("Enter on a tab", async () => {
                Tab(1)()?.focus();

                // A user needs more than a frame between both.
                await Rest();
                await app.Press("Enter");
            }, [() => Strip().startsWith("1*"), true], [ShowsPage, true]);
            await app.Step("Delete on another tab moves nothing", async () => {
                await ScrollTo(0);
                Tab(2)()?.focus();
                await app.Press("Delete");
            }, [() => Strip().startsWith("1* x2"), true], [Down, 0]);
            await app.Step("the plus", () => app.Click(Plus), [ShowsPage, true]);
            await ScrollTo(0);
            await app.Step("the settings", () => app.Click(Named(Words("SettingsPageName"), "button")),
                [ShowsPage, true]);
        },
    },
    {
        Name: "in a scrolled window the languages, a message, a drag and the window buttons work as in another",
        World: { Size: LeastWindow, Host: "Windows" },
        Errors: 1,

        /** Uses them while rows of tabs are above the window. */
        async Run(app) {
            /** The boxes of the window buttons and of the area that moves the window. */
            function WindowParts(): readonly HTMLElement[] {
                return Shown(".window-buttons, .move-area");
            }

            /** The places of these parts. */
            function Places(): string {
                return JSON.stringify(WindowParts().map(part => part.getBoundingClientRect()));
            }

            await FillWindow(app);
            await ScrollTo(0);
            const places = Places();
            await app.Step("the languages", async () => {
                await ScrollTo(_slightlyScrolled);
                await app.Click(Named(Words("LanguageButtonName"), "button"));
            }, [Count(".pop-up"), 1], [Down, _slightlyScrolled]);
            await app.Step("each language is in reach", null, [() => FingerFaults(".pop-up"), ""]);
            await app.Detail("the list lies in the window", null,
                [() => Contains(WindowBox(), Need(".pop-up").getBoundingClientRect()), true]);
            await app.Press("Escape");
            await app.Step("the window buttons stay above the tabs", () => ScrollTo(_scrolled), [Places, places],
                [() => WindowParts().length > 0, true], [() => WindowParts().filter(part => {
                    const { Left: left, Top: top } = Middle(part);
                    return document.elementFromPoint(left, top)?.closest(".strip-entry") !== null;
                }).length, 0]);
            const id = LowerTab();
            await app.Step("a drag", () => app.Drag(Tab(id + 1), () => {
                const { left, top, height } = Tab(id)()?.getBoundingClientRect() ?? new DOMRect();
                return { Left: Math.round(left + 8), Top: Math.round(top + height / 2) };
            }), [() => Strip().includes(`${String(id + 1)}* ${String(id)}`), true], [Down, _scrolled]);
            await ScrollTo(0);
            await app.Step("a message that comes at the top", () => {
                app.MeetError("A made-up error.");
            }, [() => Contains(WindowBox(), Need(".toast").getBoundingClientRect()), true], [Down, 0]);
            await app.Step("at the end", () => ScrollTo(100_000), [ShowsPage, true],
                [() => Contains(WindowBox(), Need(".toast").getBoundingClientRect()), true]);
            await app.Step("its X", () => app.Click(Button("CloseToastButtonName")), [Count(".toast"), 0]);
        },
    },
    {
        Name: "a finger drags a tab up to another row while the window has nothing to scroll",
        HasTouch: true,
        Engines: ["chromium"],
        World: { Size: LeastWindow },

        /** Moves a tab of the second row straight up. */
        async Run(app) {
            await app.Step("five tabs", () => app.Press(Array.from({ length: 4 }, () => "Control+KeyT").join(" ")),
                [Count("[role=tab]"), 5]);
            const first = Tab(1)()?.getBoundingClientRect() ?? new DOMRect();
            const lower = Shown("[role=tab]").find(tab => tab.getBoundingClientRect().top >= first.bottom - 1);
            const id = Number(lower?.id.slice("tab-".length));
            const left = Math.round(first.left + 12);
            await app.Step("the drag", async () => {
                const { top, height } = lower?.getBoundingClientRect() ?? new DOMRect();
                await app.Swipe({ Left: left, Top: Math.round(top + height / 2) },
                    { Left: left, Top: Math.round(first.top + first.height / 2) });
            }, [() => Strip().split(" ")[0]?.startsWith(String(id)), true], [Down, 0]);
            await See(Count("[role=tab]"), 5);
        },
    },
];