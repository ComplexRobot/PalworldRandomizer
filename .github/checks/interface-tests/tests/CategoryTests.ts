import type { ITest } from "../page/ITest.ts";
import {
    Button, Category, Count, Focus, HasRing, InPage, Main, MenuRow, Need, Page, PageButton, Plus, ScrollPlace, Shown,
    Strip, Tab, TextOf,
} from "../page/Looks.ts";
import { BoxOf, Handle, HideButton, PartsBox, Stands, Strips, StripOf } from "../page/PagePanels.ts";
import { RandomizerFile } from "../page/SavedFiles.ts";
import { OpenCategory, RandomizerCategories, Setting } from "../page/SettingRows.ts";
import type { TestApp } from "../page/TestApp.ts";
import { Words } from "../page/Texts.ts";
import { Rest, See, Still } from "../page/Waiting.ts";

/** Whether the part of the page is at its end. */
function IsAtEnd(): boolean {
    return Main().scrollTop >= Main().scrollHeight - Main().clientHeight - 1;
}

/** The keys that scroll, each with what it does to the main part at its top or where the key before left it. */
const _keys: readonly (readonly [string, () => boolean])[] = [["ArrowDown", () => ScrollPlace() > 0],
    ["ArrowUp", () => ScrollPlace() === 0], ["PageDown", () => ScrollPlace() > 0],
    ["PageUp", () => ScrollPlace() === 0], ["Space", () => ScrollPlace() > 0], ["End", IsAtEnd],
    ["Home", () => ScrollPlace() === 0]];

/** Fails unless the last keys scroll the main part, which has the focus, with a ring around it or without one. */
async function CheckKeys(app: TestApp, name: string, hasRing: boolean, count: number): Promise<void> {
    /** Whether the main part has the keyboard with the wanted ring, or what has it. */
    function IsRight(): true | string {
        return document.activeElement === Main() && HasRing() === hasRing || `${Focus()} ${String(HasRing())}`;
    }

    await app.Step(`${name}: the main part has the keyboard`, null, [IsRight, true]);
    Main().scrollTop = 0;
    await Rest();

    for (const [key, look] of _keys.slice(-count)) {
        await app.Step(`${name}: ${key}`, () => app.Press(key), [look, true]);
        await Still(ScrollPlace);
    }

    await app.Step(`${name}: the main part still has it`, null, [IsRight, true]);
}

/** The place of the panel with the categories, and whether it is hidden. */
function PanelPlace(): string {
    const [box, whole] = [BoxOf("Categories"), PartsBox()];
    return `${Strips()} ${[box.left - whole.left, box.width].map(Math.round).join(" ")}`;
}

/**
 * The tests of the pages with categories. A test of the logic scrolls nothing and moves no focus by a click, so it
 * cannot show which part a key scrolls, and that a page comes back at its place.
 */
export const CategoryTests: readonly ITest[] = [
    ...(["Settings", "RandomizerSettings"] as const).map((page): ITest => ({
        Name: `the keys scroll the page ${page} right after it opens, after a click on its text and after Tab`,
        World: { Size: [1000, 420] },

        /** Presses each key that scrolls. */
        async Run(app) {
            await app.Click(PageButton(page));
            await See(() => Shown(".category", Page()).length > 0, true);

            if (page === "RandomizerSettings") {
                await OpenCategory(app, "AdditionalSettings");
                await app.Click(InPage(".docked-part h2"));
            }

            await CheckKeys(app, "at first", false, _keys.length);
            await app.Step("a click on a text", async () => {
                Shown(".category", Page())[0]?.focus();
                await app.Click(InPage(page === "Settings" ? ".docked-part p" : "span.setting-label"));
            }, [() => document.activeElement === Main(), true], [HasRing, false]);
            await app.Step("Tab from the list", async () => {
                Shown(".category", Page()).at(-1)?.focus();
                await app.Press("Tab");

                // The border between the list and the main part takes the key in between.
                if (document.activeElement?.role === "separator") {
                    await app.Press("Tab");
                }
            }, [() => document.activeElement === Main(), true]);
            await CheckKeys(app, "after Tab", true, 2);
        },
    })),
    {
        Name: "Tab reaches the main part of a category whose settings are all switched off",
        World: { Size: [1000, 420] },

        /** Switches the randomizer off and opens a category that needs it. */
        async Run(app) {
            await app.Jump(PageButton("RandomizerSettings"));
            await OpenCategory(app, "AreaGroupType");
            await app.Click(Setting("MethodNone"));
            await OpenCategory(app, "Probability", target => app.Click(target));
            await app.Step("the focus is in the list after the click", null, [Focus, Words("ProbabilityCategoryName")]);
            await app.Step("Tab", async () => {
                Shown(".category", Page()).at(-1)?.focus();
                await app.Press("Tab");

                if (document.activeElement?.role === "separator") {
                    await app.Press("Tab");
                }
            }, [() => document.activeElement === Main(), true], [HasRing, true]);
            await app.Step("End", () => app.Press("End"), [IsAtEnd, true]);
        },
    },
    {
        Name: "each category opens at its top and keeps its place while another one shows",
        World: { Size: [1000, 500] },

        /** Scrolls a category, and comes back to it by each way. */
        async Run(app) {
            await app.Jump(PageButton("RandomizerSettings"));
            await OpenCategory(app, "SpawnGroupSettings");
            await app.Step("a scrolled category", async () => {
                Main().scrollTop = 200;
                await Rest();
            }, [ScrollPlace, 200]);

            for (const category of RandomizerCategories.filter(name => name !== "SpawnGroupSettings")) {
                await app.Step(`${category} opens at its top`, () => OpenCategory(app, category), [ScrollPlace, 0]);
                await app.Step(`back from ${category}`, () => app.Click(Button("BackButtonName")),
                    [Category, Words("SpawnGroupSettingsCategoryName")], [ScrollPlace, 200]);
            }

            await app.Step("by its button", async () => {
                await OpenCategory(app, "Probability", target => app.Click(target));
                await OpenCategory(app, "SpawnGroupSettings", target => app.Click(target));
            }, [ScrollPlace, 200]);
        },
    },
    {
        Name: "back and forward lead through the categories of the page in use of two that show",
        World: { Size: [1800, 800] },

        /** Uses the history of a docked page. */
        async Run(app) {
            /** What the button says about itself. */
            function StateOfButton(name: string): string {
                return Button(name)()?.getAttribute("aria-disabled") ?? "no button";
            }

            await app.Jump(PageButton("Settings"));
            await OpenCategory(app, "Licenses");
            await app.Click(Plus);
            await app.OpenMenu(Tab(1));
            await app.Click(MenuRow("DockTabLeftRowName"));
            await app.Step("the other page has no history", null, [Strip, "1< 2*"],
                [() => StateOfButton("BackButtonName") !== "false", true]);
            await app.Step("a click into the docked page", () => app.Click(() => Need(".licenses")), [Strip, "1<* 2"],
                [() => StateOfButton("BackButtonName") !== "true", true]);
            await app.Step("back", () => app.Click(Button("BackButtonName")), [Category, Words("SetupCategoryName")],
                [Strip, "1<* 2"]);
            await app.Step("forward by the keys", () => app.Press("Alt+ArrowRight"),
                [Category, Words("LicensesCategoryName")], [Strip, "1<* 2"]);
        },
    },
    {
        Name: "the panel with the categories stays as it is in back and forward, and a further tab starts with it",
        World: { Size: [1600, 900] },

        /** Moves and hides the panel in two tabs. */
        async Run(app) {
            await app.Jump(PageButton("Settings"));
            await app.Step("the panel goes to the right edge", () => app.Drag(Handle("Categories"), () => {
                const { right, top, height } = PartsBox();
                return { Left: Math.round(right - 4), Top: Math.round(top + height / 2) };
            }), [() => Stands("Categories", "Right", null), true]);
            const open = PanelPlace();
            await app.Step("another category", () => OpenCategory(app, "Licenses"), [PanelPlace, open]);
            await app.Step("back", () => app.Click(Button("BackButtonName")), [Category, Words("SetupCategoryName")],
                [PanelPlace, open]);
            await app.Step("the panel hides", () => app.Click(HideButton("Categories")), [Strips, "Categories"]);
            const hidden = PanelPlace();
            await app.Step("forward", () => app.Click(Button("ForwardButtonName")), [PanelPlace, hidden],
                [() => Shown(".licenses", Page()).length, 1]);
            await app.Step("a further tab", async () => {
                await app.Click(Plus);
                await app.Jump(PageButton("Settings"));
            }, [Strip, "1 2*"], [PanelPlace, hidden]);
            await app.Step("the panel opens there", () => app.Click(StripOf("Categories")), [PanelPlace, open]);
            await app.Step("and goes to the left", () => app.Drag(Handle("Categories"), () => {
                const { left, top, height } = PartsBox();
                return { Left: Math.round(left + 4), Top: Math.round(top + height / 2) };
            }), [() => Stands("Categories", "Left", null), true]);
            await app.Step("the first tab is as it was", () => app.Click(Tab(1)), [PanelPlace, hidden]);
        },
    },
    {
        Name: "a scrolled page keeps its place and the focus of its text box when the menu of its tab docks the tab",
        World: { Size: [1300, 420] },

        /** Docks the page and brings it back. */
        async Run(app) {
            await app.Jump(PageButton("Settings"));
            await app.Click(Plus);
            await app.Click(Tab(1));

            /** The first text box of the page that takes a text. */
            function TextBox(): HTMLElement | null {
                return Page().querySelector<HTMLElement>("textarea:not([readonly])");
            }

            await app.Step("the text box is out of sight", async () => {
                TextBox()?.focus({ preventScroll: true });
                Main().scrollTop = 30;
                await Rest();
            }, [ScrollPlace, 30], [() => (TextBox()?.getBoundingClientRect().top ?? 0) > innerHeight, true]);

            for (const row of ["DockTabBottom", "DockTabLeft"]) {
                const strip = Strip();
                await app.Step(row, async () => {
                    await app.OpenMenu(Tab(1));
                    await app.Click(MenuRow(`${row}RowName`));
                }, [Count(".pop-up"), 0], [() => Strip() !== strip, true],
                [() => document.activeElement === TextBox(), true]);
                await Rest();
                await app.Step("its place", null, [ScrollPlace, 30]);
            }
        },
    },
    {
        Name: "a double click on a page button opens the page and presses nothing in it",

        /** Opens each page with categories by two quick clicks. */
        async Run(app) {
            for (const [page, first] of [["RandomizerSettings", "AreaSelections"], ["Settings", "Setup"]] as const) {
                const before = JSON.stringify([app.Saved(RandomizerFile), app.Saved()]);
                await app.Step(page, () => app.DoubleClick(PageButton(page)),
                    [Category, Words(`${first}CategoryName`)]);
                await Rest();
                await app.Step("nothing changed", null,
                    [() => JSON.stringify([app.Saved(RandomizerFile), app.Saved()]), before], [Count(".pop-up"), 0]);
                await app.Click(Plus);
            }
        },
    },
    {
        Name: "a double tap on a page, on the strip of its categories and on a category presses nothing below",
        HasTouch: true,
        World: { Size: [390, 700] },

        /** Taps each of them twice. */
        async Run(app) {
            const before = JSON.stringify(app.Saved(RandomizerFile));

            /** The number of strips of a hidden panel. */
            function StripCount(): number {
                return Shown(".panel-strip", Page()).length;
            }

            /** The number of categories to choose from. */
            function CategoryCount(): number {
                return Shown(".category", Page()).length;
            }

            await app.Step("the page", () => app.DoubleTap(PageButton("RandomizerSettings"), StripCount, 1),
                [StripCount, 1]);
            await app.Step("the strip opens the list", () =>
                app.DoubleTap(InPage(".panel-strip"), CategoryCount, RandomizerCategories.length),
            [CategoryCount, RandomizerCategories.length],
            [() => TextOf(Page().querySelector("[aria-current=true]")), Words("AreaSelectionsCategoryName")]);
            await app.Step("a category", () => app.DoubleTap(Button("SpawnGroupSettingsCategoryName"), StripCount, 1),
                [Category, Words("SpawnGroupSettingsCategoryName")], [StripCount, 1]);
            await Rest();
            await app.Step("no setting changed", null, [() => JSON.stringify(app.Saved(RandomizerFile)), before]);
        },
    },
];