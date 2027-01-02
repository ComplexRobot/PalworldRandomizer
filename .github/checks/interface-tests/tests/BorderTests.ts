import type { IPoint } from "../../../../PalworldRandomizer.DomRenderer/UI/Shared/IPoint.ts";
import { IsNear } from "../page/Boxes.ts";
import { Background, Contrast, LineContrast } from "../page/Colors.ts";
import { DropArea } from "../page/DropArea.ts";
import type { ITest } from "../page/ITest.ts";
import { LeastWindow } from "../page/LeastWindow.ts";
import {
    CloseOf, Count, Focus, Named, Need, PageButton, Pages, Parts, PlaceInUse, Plus, Shown, Strip, Tab, UndoOf,
} from "../page/Looks.ts";
import {
    BorderAfter, Borders, BoxOf, CheckContents, CoveredParts, Fill, Handle, HideButton, KeyStep, PageBorder, Stands,
    StripOf, Strips, ToldBorders, Use, WidthOf,
} from "../page/PagePanels.ts";
import { DockFirst } from "../page/TabMenu.ts";
import { TabTo } from "../page/TabTo.ts";
import { UsualTextSize } from "../page/TestApp.ts";
import { Words } from "../page/Texts.ts";
import { Stays } from "../page/Waiting.ts";

/** The least width of a page and of a panel with its border at the usual text size, in pixels. */
const _leastWidth = 320;

/** The most presses of Tab that lead from the list of the categories to the border behind it. */
const _mostTabs = 9;

/** The first border that shows. */
function Border(): HTMLElement {
    return Need(".docked-border");
}

/** The width of the panel with the categories. */
function Width(): number {
    return WidthOf("Categories");
}

/** The width in whole pixels of each page that shows, in the order of the document. */
function Widths(): string {
    return Shown(".page-place").map(place => String(Math.round(place.getBoundingClientRect().width))).join(" ");
}

/** The widths after the border between two pages moved by the pixels. */
function Moved(widths: string, distance: number): string {
    const [first = 0, second = 0] = widths.split(" ").map(Number);
    return `${String(first + distance)} ${String(second - distance)}`;
}

/** The color of the line in the border. */
function LineColor(border: Element): string {
    return getComputedStyle(border, "::before").backgroundColor;
}

/** The faults of the lines of the resting borders, which have to stand out from what lies behind them. */
function RestingLines(): string {
    return Borders().map(border => Contrast(LineColor(border), Background(border)))
        .filter(contrast => contrast < LineContrast).join(", ");
}

/** The length of the line in the border as a share of the border, in tenths. */
function LineShare(border: Element): number {
    const { height } = getComputedStyle(border, "::before");
    return Math.round(Number.parseFloat(height) / border.getBoundingClientRect().height * 10);
}

/**
 * The tests of the borders between the parts of a page and between the pages. A test of the logic has no layout, so it
 * cannot show the size of a page or a panel, and what a drag does to it.
 */
export const BorderTests: readonly ITest[] = [
    {
        Name: "the mouse drags the border beside a panel, and Escape puts it back",
        World: { Size: [1600, 900] },

        /** Drags the border of the categories. */
        async Run(app) {
            await app.Step("the settings", () => app.Jump(PageButton("Settings")), [Count(".docked-border"), 1],
                [ToldBorders, `${Words("CategoriesPanelName")} vertical 20 of 0 100`]);

            const first = Width();
            await app.Step("the panel follows while the button is down", () => app.Grab(Border, () => app.By(100, 0)),
                [Width, first + 100]);
            await app.Step("nothing is marked or scrolled", null, [() => String(getSelection()), ""],
                [() => Need(".window").scrollTop, 0]);
            await app.Step("the release keeps it", () => app.Drop(), [Width, first + 100]);
            await app.Hover(() => app.By(100, 0));
            await Stays(Width, first + 100);
            await app.Step("no part lies under the border", null, [CoveredParts, 0]);
            await app.Step("a drag back", () => app.Grab(Border, () => app.By(-100, 0)), [Width, first]);
            await app.Step("Escape", () => app.Press("Escape"), [Width, first + 100]);
            await app.Pull(() => app.By(-50, 0));
            await app.Drop();
            await Stays(Width, first + 100);
            await app.Step("a drag out of the page leaves the least width",
                () => app.Drag(Border, { Left: 2, Top: 400 }),
                [() => IsNear(Width() + Border().getBoundingClientRect().width, _leastWidth), true]);
            await app.Step("hidden and opened again it has that width", async () => {
                await app.Click(HideButton("Categories"));
                await app.Click(StripOf("Categories"));
            }, [() => IsNear(Width() + Border().getBoundingClientRect().width, _leastWidth), true]);
        },
    },
    {
        Name: "the arrow keys, Home and End move a border, whose line shows the focus",
        World: { Size: [1600, 900], HasContrast: true },

        /** Moves the border of the categories by the keys. */
        async Run(app) {
            await app.Step("the settings", () => app.Jump(PageButton("Settings")), [Count(".docked-border"), 1]);
            await app.Hover(Plus);

            const first = Width();
            const resting = LineColor(Border());
            await app.Detail("the line at rest is short", null, [() => LineShare(Border()) < 5, true],
                [() => resting === getComputedStyle(Need(".docked-panel")).backgroundColor, false]);
            await app.Step("Tab reaches the border", async () => {
                await app.Click(Named(Words("LicensesCategoryName"), ".category"));
                await TabTo(app, Border, _mostTabs);
            }, [() => document.activeElement === Border(), true], [() => LineColor(Border()) === resting, false]);
            await app.Detail("its line is whole", null, [() => LineShare(Border()), 10]);
            await app.Step("Right twice", () => app.Press("ArrowRight ArrowRight"), [Width, first + 2 * KeyStep]);
            await app.Step("Left", () => app.Press("ArrowLeft"), [Width, first + KeyStep]);
            await app.Step("Home", () => app.Press("Home"), [() => Width() < _leastWidth + 1, true],
                [() => Border().ariaValueNow, "20"]);
            await app.Step("End", () => app.Press("End"), [() => Math.round(BoxOf("Main").width), _leastWidth]);
        },
    },
    {
        Name: "a finger finds the border wide enough and drags it",
        HasTouch: true,
        Engines: ["chromium"],
        World: { Size: [1600, 900] },

        /** Drags the border of a page. */
        async Run(app) {
            await app.Step("the settings", () => app.Tap(PageButton("Settings")), [Count(".docked-border"), 1]);
            await app.Detail("it is wide enough", null, [() => Border().getBoundingClientRect().width >= 24, true]);
            const { width } = BoxOf("Categories");
            await app.Step("a drag by a finger", () => app.Swipe(Border, () => app.By(100, 0)),
                [() => Math.round(BoxOf("Categories").width - width), 100]);
        },
    },
    {
        Name: "a panel keeps its least width in a narrow window and with large text",
        World: { Size: [1600, 900] },

        /** Makes the panel as narrow as it gets, and then the window narrow and the text large. */
        async Run(app) {
            await app.Step("the settings", () => app.Jump(PageButton("Settings")), [Count(".docked-border"), 1]);

            /** The width of the panel with its border. */
            function Whole(): number {
                return Math.round(BoxOf("Categories").width + Border().getBoundingClientRect().width);
            }

            await app.Step("the least width", () => app.Drag(Border, { Left: 2, Top: 400 }), [Whole, _leastWidth]);
            await app.Step("a window with just enough room", () => app.Resize(640, 900),
                [Whole, _leastWidth], [Strips, ""]);
            await app.Step("no drag changes it there", () => app.Drag(Border, () => app.By(100, 0)),
                [Whole, _leastWidth]);
            await app.Step("large text", async () => {
                await app.Resize(1600, 900);
                await app.SetTextSize(32);
            }, [Whole, 2 * _leastWidth], [Strips, ""]);
            await app.Step("a drag with large text", () => app.Drag(Border, () => app.By(60, 0)),
                [Whole, 2 * _leastWidth + 60]);
            await app.Check();
        },
    },
    {
        Name: "a border in a column moves up and down, and a small page has none",
        World: { Size: [1600, 900] },

        /** Drags the border below the panel above the main part, and makes the window small and large. */
        async Run(app) {
            await app.Step("the page with two panels", () => app.Jump(PageButton("RandomizerGenerate")),
                [Count(".docked-border"), 2]);
            const status = BorderAfter("GenerationStatus");

            /** The height of the panel with the status. */
            function Height(): number {
                return Math.round(BoxOf("GenerationStatus").height);
            }

            const { width } = BoxOf("GenerationStatus");
            const first = Height();
            await app.Step("a drag", () => app.Drag(status, () => app.By(90, 100)), [Height, first + 100],
                [() => IsNear(BoxOf("GenerationStatus").width, width), true]);
            await app.Step("a key", async () => {
                status()?.focus();
                await app.Press("ArrowUp");
            }, [Height, first + 100 - KeyStep]);
            await app.Step("no part lies under a border", null, [CoveredParts, 0]);
            const before = Parts();
            await app.Step("a small page", () => app.Resize(420, 420), [Count(".docked-border"), 0],
                [Strips, "GenerationStatus Results"]);
            await app.Step("nor beside an open panel", () => app.Click(StripOf("GenerationStatus")),
                [Count(".docked-border"), 0], [Strips, "Results"]);
            await app.Step("the sizes are back in a large one", () => app.Resize(1600, 900),
                [Count(".docked-border"), 2], [Parts, before], [Height, first + 100 - KeyStep]);
            await app.Step("the least height", () => app.Drag(status, { Left: 300, Top: 5 }), [() =>
                Math.round(BoxOf("GenerationStatus").height + (status()?.getBoundingClientRect().height ?? 0)), 160]);
        },
    },
    {
        Name: "the lines of the resting borders stand out",
        HasOnlyDetails: true,
        World: { Size: [2200, 900] },

        /** Looks at a border between two pages and at those in the docked page. */
        async Run(app) {
            await DockFirst(app, "RandomizerGenerate");
            await app.Step("three borders at rest", () => app.Hover(Plus), [() => Borders().length, 3]);
            await app.Detail("their lines stand out", null, [RestingLines, ""]);
        },
    },
    {
        Name: "the border between two pages follows the mouse and leaves the page in use",
        World: { Size: [1600, 900], Language: "de" },

        /** Drags the border between a docked page and the one in the middle. */
        async Run(app) {
            await DockFirst(app, "Settings");
            const border = PageBorder();
            await app.Step("a screen reader gets its name and its place", null,
                [() => ToldBorders([border]),
                    `${Words("SettingsPageName")} vertical 33 of 0 100`]);
            const first = Widths();

            /** The place of the border, away from what a page puts on it. */
            function BorderPlace(): IPoint {
                const box = border.getBoundingClientRect();
                return { Left: Math.round(box.left + box.width / 2), Top: 500 };
            }

            await app.Step("the pages follow", () => app.Grab(BorderPlace, () => app.By(100, 0)),
                [Widths, Moved(first, 100)], [Strip, "1< 2*"]);
            await app.Step("the release", () => app.Drop(), [Widths, Moved(first, 100)], [Strip, "1< 2*"]);
            await app.Step("a drag back and Escape", async () => {
                await app.Grab(BorderPlace, () => app.By(-100, 0));
                await app.Press("Escape");
                await app.Pull(() => app.By(-40, 0));
                await app.Drop();
            }, [Widths, Moved(first, 100)]);
            await app.Step("the keys move it", async () => {
                border.focus();
                await app.Press("ArrowLeft ArrowLeft ArrowRight");
            }, [Widths, Moved(first, 100 - KeyStep)], [Strip, "1< 2*"]);
            await app.Step("no page gets smaller than the least width",
                () => app.Drag(BorderPlace, { Left: 1_595, Top: 500 }),
                [() => Widths().split(" ").at(-1), String(_leastWidth)]);
            await app.Step("a small window has no border", () => app.Resize(500, 700), [() => Borders().length, 0],
                [Pages, "2:0,0,10,10"]);
        },
    },
    {
        Name: "the pages keep their shares in another window, for another tab and after a closed tab",
        World: { Size: [1600, 900] },

        /** Moves the border and changes what lies around it. */
        async Run(app) {
            await DockFirst(app, "SpawnEditor");

            await app.Step("the border moves", () => app.Drag(PageBorder, () => app.By(130, 0)), [Strip, "1< 2*"]);

            /** The part of the width that the first page has, in steps of two percent. */
            function Share(): number {
                return Math.round(Need(".page-place").getBoundingClientRect().width
                    / Need(".page-area").getBoundingClientRect().width * 50);
            }

            const [first, widths] = [Share(), Widths()];
            await app.Step("a narrow window", () => app.Resize(1200, 900), [Share, first]);
            await app.Step("a wide one again", () => app.Resize(1600, 900), [Widths, widths]);
            await app.Step("another tab", () => app.Click(Plus), [Strip, "1< 2 3*"], [Widths, widths]);
            await app.Step("the docked tab closes", () => app.Click(CloseOf(1)), [Strip, "x1 2 3*"],
                [() => Borders().length, 0]);
            await app.Step("and comes back", () => app.Click(UndoOf(1)), [Strip, "1<* 2 3"], [Widths, widths]);
        },
    },
    {
        Name: "the text, the marked words and the place of each page stay while a border and a tab move",
        World: { Size: [2400, 700] },

        /** Fills a docked page and moves a panel, the border between the pages and the tab. */
        async Run(app) {
            await DockFirst(app, "RandomizerGenerate");
            const parts = [...document.querySelectorAll<HTMLElement>(".docked-part, .panel-body")];
            Fill(parts);
            await Use(parts);

            await app.Step("a panel moves in the docked page", () => app.Drag(Handle("Results"), () => {
                const { left, top, height } = Need("[data-part=Main]").getBoundingClientRect();
                return { Left: Math.round(left + 30), Top: Math.round(top + height / 2) };
            }), [Strip, "1<* 2"], [() => Stands("Results", "Left", "Main"), true]);
            await CheckContents(app, parts);
            const inside = Parts();
            await app.Step("a panel over the other page moves nowhere", () => app.Grab(Handle("Results"),
                { Left: 2_000, Top: 400 }), [Count(DropArea), 0]);
            await app.Drop();
            await Stays(Parts, inside);
            await app.Step("the border between the pages moves", () =>
                app.Drag(PageBorder, () => app.By(100, 0)), [() => Stands("Results", "Left", "Main"), true]);
            await CheckContents(app, parts);
            await app.Step("the area for a tab lies above each border",
                () => app.Grab(Tab(1), { Left: 1_200, Top: 500 },
                    { Left: 1_200, Top: 70 }), [Count(DropArea), 1], [() => {
                    const area = Need(DropArea);
                    area.style.pointerEvents = "auto";
                    const { bottom } = area.getBoundingClientRect();
                    const hidden = Borders().map(border => border.getBoundingClientRect())
                        .filter(border => border.top < bottom - 4 && document.elementFromPoint(border.left
                            + border.width / 2, border.top + 2) !== area);
                    area.style.pointerEvents = "";
                    return hidden.length;
                }, 0]);
            await app.Step("Escape", () => app.Press("Escape"), [Count(DropArea), 0]);
            await CheckContents(app, parts);
            await app.Drop();
            await app.Step("the tab docks at the right", () => app.Drag(Tab(1), { Left: 1_200, Top: 400 },
                { Left: 2_390, Top: 400 }), [Strip, "1>* 2"]);
            await CheckContents(app, parts);
        },
    },
    {
        Name: "an arrangement survives a small window and large text",
        World: { Size: [2400, 900] },

        /** Arranges pages and panels, makes the window small and the text large, and goes back. */
        async Run(app) {
            await DockFirst(app, "RandomizerGenerate");
            await app.Step("the user arranges the docked page", async () => {
                await app.Click(HideButton("GenerationStatus"));
                await app.Drag(BorderAfter("Main"), () => app.By(-60, 0));
            }, [Strips, "GenerationStatus"], [Strip, "1<* 2"]);
            const [pages, parts] = [Pages(), Parts()];
            await app.Step("the smallest window with large text", async () => {
                await app.Resize(...LeastWindow);
                await app.SetTextSize(32);
            }, [Pages, "1:0,0,10,10"], [Strips, "GenerationStatus Results"]);
            await app.Step("a panel opens there", () => app.Click(StripOf("Results")), [Strips, "GenerationStatus"]);
            await app.Step("the other page", () => app.Click(Tab(2)), [Pages, "2:0,0,10,10"]);
            await app.Step("and back", async () => {
                await app.SetTextSize(UsualTextSize);
                await app.Resize(2400, 900);
                await app.Click(Tab(1));
            }, [Pages, pages], [Parts, parts], [Strip, "1<* 2"]);
        },
    },
    {
        Name: "the keyboard stays in the page in use when the control with the focus goes",
        World: { Size: [1300, 800] },

        /** Takes borders, panels and tabs away while they have the focus. */
        async Run(app) {
            /** Whether the page in use has the keyboard. */
            function IsInUse(): boolean {
                return PlaceInUse().contains(document.activeElement);
            }

            await DockFirst(app, "Settings");

            await app.Step("a small window takes the border", async () => {
                PageBorder().focus();
                await app.Resize(600, 800);
            }, [() => Borders().length, 0], [IsInUse, true]);
            await app.Step("a closed tab takes the border", async () => {
                await app.Resize(1300, 800);
                PageBorder().focus();
                await app.Click(CloseOf(1));
            }, [Strip, "x1 2*"], [IsInUse, true]);
            await app.Step("a click on the selected tab that has the focus", async () => {
                Tab(2)()?.focus();
                await app.Click(Tab(2));
            }, [IsInUse, true], [Focus, Words("SearchPagesHint")]);
            await app.Step("its menu", async () => {
                Tab(2)()?.focus();
                await app.OpenMenu(Tab(2));
                await app.Press("Escape");
            }, [Count(".pop-up"), 0], [IsInUse, true]);
            await app.Step("a page whose focus lies in a hidden panel", async () => {
                await app.Click(UndoOf(1));
                await app.Resize(2200, 800);
                await app.Click(Named(Words("SetupCategoryName"), ".category"));
                await app.Click(Tab(2));
                await app.Resize(1300, 800);
                await app.Click(Tab(1));
            }, [Strip, "1<* 2"], [IsInUse, true], [() => document.activeElement?.checkVisibility(), true]);
            await app.Step("a text box of the page keeps the focus over another tab", async () => {
                await app.Click(Named(Words("FileDateFormatName"), "textarea"));
                await app.Click(Tab(2));
                await app.Click(Tab(1));
            }, [Focus, Words("FileDateFormatName")]);
        },
    },
];