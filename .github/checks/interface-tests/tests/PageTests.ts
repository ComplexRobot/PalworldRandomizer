import { AllPages } from "../page/AllPages.ts";
import { Contains, IsNear } from "../page/Boxes.ts";
import type { ITest } from "../page/ITest.ts";
import {
    Button, Category, Count, Focus, HasRing, InPage, Main, Named, Need, NeedAs, One, Page, PageButton, Plus,
    ScrollPlace, Shown, Strip, Tab, TextOf, Toasts, ValueOf,
} from "../page/Looks.ts";
import { HasText } from "../page/PageFaults.ts";
import { Words } from "../page/Texts.ts";
import { Rest } from "../page/Waiting.ts";

/** The titles of the buttons on the New Tab page. */
function PageButtons(): string {
    return Shown(".page-button-title", Page()).map(TextOf).join(" | ");
}

/** The titles of the pages of the names. */
function Titles(...names: readonly string[]): string {
    return names.map(name => Words(`${name}PageName`)).join(" | ");
}

/** The font of the symbols. */
const _symbolFont = "Fluent System Icons";

/**
 * The tests of the New Tab page and of what each page has around it. A test of the logic loads no font, scrolls nothing
 * and has no layout, so it cannot show a symbol, a message over the page and the place of a page.
 */
export const PageTests: readonly ITest[] = [
    {
        Name: "the New Tab page lists the pages, finds them by a search and opens one in the same tab",
        World: { Language: "de" },

        /** Searches a page and opens it. */
        async Run(app) {
            await app.Step("each page has a button with its description below", null,
                [PageButtons, Titles(...AllPages)], [() => document.title, Words("WindowTitle")]);
            await app.Detail("the description stands below the title", null,
                [() => Shown(".page-button").every(button => {
                    const [title, text] = [".page-button-title", ".page-button-description"]
                        .map(part => Need(part, button).getBoundingClientRect());
                    return title !== undefined && text !== undefined && text.top >= title.bottom - 1;
                }), true]);
            await app.Step("a search without a match", () => app.Type("no such page"), [PageButtons, ""],
                [() => TextOf(One(".no-matches")()), Words("NoMatchingPages")]);
            await app.Step("a search with one", async () => {
                NeedAs(HTMLInputElement, ".search-box").select();
                await app.Put(Words("SpawnEditorPageName").toUpperCase());
            }, [PageButtons, Titles("SpawnEditor")]);
            await app.Step("the page opens in the same tab", () => app.Click(PageButton("SpawnEditor")), [Strip, "1*"],
                [() => TextOf(Tab(1)()), Words("SpawnEditorPageName")], [() => document.title, Words("WindowTitle")]);
            await app.Step("a new tab has an empty search", () => app.Click(Plus), [Strip, "1 2*"],
                [ValueOf(".search-box"), ""], [PageButtons, Titles(...AllPages)]);
        },
    },
    {
        Name: "the search box shows its focus in a contrast theme, and Enter opens the page of the button",
        World: { HasContrast: true },

        /** Walks from the search box to a page. */
        async Run(app) {
            await app.Step("the ring", null, [HasRing, true], [Focus, Words("SearchPagesHint")]);
            await app.Step("Tab goes to the first page", () => app.Press("Tab"),
                [Focus, Words("RandomizerSettingsPageName")], [HasRing, true]);
            await app.Step("a held Enter opens it once", () => app.Press("Enterx3"),
                [Category, Words("AreaSelectionsCategoryName")], [Strip, "1*"]);
        },
    },
    {
        Name: "each page has its symbol in its tab, drawn in the font of the app",

        /** Opens each page in a tab. */
        async Run(app) {
            for (const page of AllPages) {
                await app.Step(`the page ${page}`, async () => {
                    await app.Click(PageButton(page));
                    await app.Click(Plus);
                }, [PageButtons, Titles(...AllPages)]);
            }

            /** The symbols of the tabs. */
            function Symbols(): readonly string[] {
                return Shown(".tab .symbol").map(symbol => symbol.textContent);
            }

            await app.Step("no two pages share a symbol", null, [() => new Set(Symbols()).size, 5],
                [() => Shown(".symbol").every(symbol => symbol.getBoundingClientRect().width > 0), true]);
            await app.Step("the font is there and each symbol has it", null, [() => [...document.fonts]
                .some(font => font.family.includes(_symbolFont) && font.status === "loaded"), true],
            [() => Shown(".symbol").every(symbol => getComputedStyle(symbol).fontFamily.includes(_symbolFont)), true]);
        },
    },
    {
        Name: "each error shows a message over the page, whose X closes it alone",
        World: { Size: [900, 600], HasContrast: true },
        Errors: 2,

        /** Lets the page meet two errors. */
        async Run(app) {
            await app.Step("two errors", () => {
                app.MeetError("The first made-up error.");
                app.MeetError("The second made-up error.");
            }, [Count(".toast"), 2], [() =>
                Shown(".toast").every(toast => HasText(toast, Words("UnhandledErrorTitle"))), true]);
            const area = Need(".content").getBoundingClientRect();
            await app.Step("a reader tells them", null, [() => Shown(".toast")[0]?.getAttribute("role"), "alert"]);
            await app.Detail("they lie over the page", null, [() => Shown(".toast")
                .every(toast => Contains(area, toast.getBoundingClientRect())), true]);
            await app.Step("the whole page marked holds their texts and no button", () => {
                getSelection()?.selectAllChildren(document.body);
            }, [() => String(getSelection()).includes("The second made-up error."), true],
            [() => String(getSelection()).includes(Words("NewTabPageName")), false]);
            await app.Step("the X closes the first one", async () => {
                getSelection()?.removeAllRanges();
                await app.Click(Button("CloseToastButtonName"));
            }, [Count(".toast"), 1], [() => HasText(Need(".toast"), "The second made-up error."), true]);
            await app.Step("it has the focus of the page behind it", null, [Focus, Words("SearchPagesHint")]);
        },
    },
    {
        Name: "the status bar ends the window below the page",
        HasOnlyDetails: true,

        /** Looks at the end of the window. */
        async Run(app) {
            await app.Detail("the bar", null, [() => IsNear(Need(".status-bar").getBoundingClientRect().bottom,
                innerHeight), true], [() => {
                const pages = Need(".page-area").getBoundingClientRect();
                return Need(".status-bar").getBoundingClientRect().top >= pages.bottom - 1;
            }, true], [() => TextOf(Need(".status-bar")), ""]);
        },
    },
    {
        Name: "the licenses load only when the user opens them, and scroll",

        /** Opens the licenses on the Settings page. */
        async Run(app) {
            /** How often the page asked for the licenses. */
            function Requests(): number {
                return performance.getEntriesByType("resource")
                    .filter(entry => entry.name.endsWith("Notices.txt")).length;
            }

            await app.Step("the category", async () => {
                performance.clearResourceTimings();
                await app.Click(PageButton("Settings"));
                await app.Click(Named(Words("LicensesCategoryName"), ".category"));
                await Rest();
            }, [Category, Words("LicensesCategoryName")], [Requests, 0]);
            await app.Step("the text", () => app.Click(InPage(".licenses summary")), [Requests, 1],
                [() => NeedAs(HTMLTextAreaElement, ".licenses-text").value.startsWith("A line of the notices"), true],
                [() => Need(".licenses-text").scrollHeight > Need(".licenses-text").clientHeight, true]);
            await app.Step("the wheel scrolls it", () => app.Scroll(One(".licenses-text"), 300),
                [() => Need(".licenses-text").scrollTop > 0, true]);
        },
    },
    {
        Name: "each tab keeps the place and the focus of its page",
        World: { Size: [1000, 400] },

        /** Scrolls a page and goes to other tabs and back. */
        async Run(app) {
            await app.Step("the settings in a second tab", async () => {
                await app.Click(Plus);
                await app.Click(PageButton("Settings"));
                Named(Words("ChooseFileButtonName"), "button")()?.focus();
                Main().scrollTop = 40;
                await Rest();
            }, [ScrollPlace, 40]);
            const focus = Focus();
            await app.Step("Ctrl+Tab goes to the search", () => app.Press("Control+Tab"), [Strip, "1* 2"],
                [Focus, Words("SearchPagesHint")]);
            await app.Step("typing goes there", () => app.Type("edit"), [ValueOf(".search-box"), "edit"]);
            await app.Step("a click on the tab goes back", () => app.Click(Tab(2)), [ScrollPlace, 40], [Focus, focus]);
            await app.Step("a drag of the tab leaves the page", () => app.Drag(Tab(2), () => {
                const { left, top, height } = Need("#tab-1").getBoundingClientRect();
                return { Left: Math.round(left + 4), Top: Math.round(top + height / 2) };
            }), [Strip, "2* 1"], [ScrollPlace, 40], [Focus, focus]);
            await app.Step("the search is as it was", () => app.Press("Control+Shift+Tab"), [Strip, "2 1*"],
                [ValueOf(".search-box"), "edit"], [Focus, Words("SearchPagesHint")]);
        },
    },
    {
        Name: "on a touch screen no page brings the keyboard up by itself, and no text box zooms",
        HasTouch: true,
        World: { Size: [390, 700] },

        /** Goes from tab to tab by a finger. */
        async Run(app) {
            await app.Step("two tabs", () => app.Tap(Plus), [Strip, "1 2*"], [Focus, "page"]);
            await app.Step("the other tab", () => app.Tap(Tab(1)), [Strip, "1* 2"], [Focus, "page"]);
            await app.Detail("the text is large enough for an iPhone", null,
                [() => Number.parseFloat(getComputedStyle(Need(".search-box")).fontSize) >= 16, true]);
        },
    },
    {
        Name: "a page that fails shows a message in its place, and the other tabs still work",
        Errors: 1,

        /** Makes the search fail while the page is drawn. */
        async Run(app) {
            const own = Object.getOwnPropertyDescriptor(String.prototype, "trim") ?? {};

            /** Has the search work again. */
            function Mend(): void {
                Object.defineProperty(String.prototype, "trim", own);
            }

            app.Undo(Mend);
            await app.Step("two tabs", () => app.Click(Plus), [Strip, "1 2*"]);
            await app.Step("the page fails", async () => {
                String.prototype.trim = function (this: string) {
                    if (this === "fail") {
                        throw new Error("A made-up error of a page.");
                    }

                    return this.replaceAll(/^\s+|\s+$/g, "");
                };
                await app.Put("fail");
            }, [() => TextOf(One(".drawing-failure h2")()), Words("UnhandledErrorTitle")],
            [() => HasText(Need(".drawing-failure"), Words("FailedPageText")), true]);
            await app.Step("the error log has the place of the error", null,
                [() => app.Host.Errors.join("").includes("A made-up error of a page."), true]);
            await app.Step("the other tab", async () => {
                Mend();
                await app.Click(Tab(1));
            }, [Strip, "1* 2"], [PageButtons, Titles(...AllPages)], [Toasts, ""]);
        },
    },
];