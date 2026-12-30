import { IsNear } from "../page/Boxes.ts";
import { FingerFaults } from "../page/FingerFaults.ts";
import type { ITest } from "../page/ITest.ts";
import {
    Button, Category, Count, Focus, HasRing, Need, Rows, Shown, Strip, TextOf,
} from "../page/Looks.ts";
import { OpenCategory, OpenRandomizer, RandomizerCategories } from "../page/SettingRows.ts";
import type { TestApp } from "../page/TestApp.ts";
import { Words } from "../page/Texts.ts";

/** The titles of the categories at the places, as the list of a button shows them. */
function Entries(...places: readonly number[]): string {
    return places.map(place => Words(`${RandomizerCategories[place] ?? ""}CategoryName`)).join(" | ");
}

/** What is wrong with the place of the open list below the button. */
function ListFault(name: string): string {
    const [list, button] = [Need(".pop-up"), Button(name)() ?? document.body]
        .map(element => element.getBoundingClientRect());
    return list !== undefined && button !== undefined && list.top >= button.bottom && IsNear(list.left, button.left)
        ? "" : "not below the start of its button";
}

/** The categories in the list with a line at their start, which marks the open one in a contrast theme. */
function MarkedCategories(): string {
    return Shown(".category")
        .filter(category => Number.parseFloat(getComputedStyle(category).borderInlineStartWidth) > 0)
        .map(TextOf).join(" | ");
}

/** Opens the page of the randomizer and its first five categories. */
async function VisitCategories(app: TestApp): Promise<void> {
    await OpenRandomizer(app, "AreaSelections", target => app.Click(target));

    for (const category of RandomizerCategories.slice(1, 5)) {
        await OpenCategory(app, category, target => app.Click(target));
    }
}

/**
 * The tests of the buttons for back and forward. A test of the logic gets no menu of a browser and no shortcut of one,
 * so it cannot show that the app takes their place, and where the focus is afterward.
 */
export const HistoryTests: readonly ITest[] = [
    {
        Name: "a right click on back and forward lists where they lead, for the mouse and the keys",

        /** Goes through the lists of both buttons. */
        async Run(app) {
            await VisitCategories(app);
            await app.Detail("the buttons lie between the tabs and the page", null, [() => Shown(".history-button")
                .map(button => button.getBoundingClientRect()).filter(button => button.height > 0
                    && button.top >= Need(".tab-strip").getBoundingClientRect().bottom - 1
                    && button.bottom <= Need(".page-area").getBoundingClientRect().top + 1).length, 2]);
            await app.Step("the list of back", () => app.Canceled("contextmenu", () =>
                app.OpenMenu(Button("BackButtonName"))), [Count(".pop-up"), 1],
            [() => Rows().startsWith(Entries(3, 2, 1, 0)), true]);
            await app.Detail("it lies below its button", null, [() => ListFault("BackButtonName"), ""]);
            await app.Step("Escape closes it", () => app.Press("ArrowDown Escape"), [Count(".pop-up"), 0],
                [Focus, Words("BackButtonName")]);
            await app.Step("the second row by the keys", async () => {
                await app.OpenMenu(Button("BackButtonName"));
                await app.Press("ArrowDown Enter");
            }, [Category, Entries(2)], [Focus, Words("BackButtonName")]);
            await app.Step("the list of forward", () =>
                app.Canceled("contextmenu", () => app.OpenMenu(Button("ForwardButtonName"))),
            [Rows, Entries(3, 4)]);
            await app.Detail("it lies below its button too", null, [() => ListFault("ForwardButtonName"), ""]);
            await app.Step("a click on its last row", () => app.Click(() => Shown(".pop-up .pop-up-row")[1] ?? null),
                [Category, Entries(4)], [Focus, Words("ForwardButtonName")]);
            app.LeaveOutPositionArea();
            await app.Step("the list in an older web view", () => app.OpenMenu(Button("BackButtonName")),
                [Count(".pop-up"), 1], [() => FingerFaults(".pop-up"), ""]);
            await app.Detail("it lies below its button there", null, [() => ListFault("BackButtonName"), ""]);
        },
    },
    {
        Name: "back and forward keep the focus at both ends, and the keys go on from there",

        /** Clicks the buttons to both ends. */
        async Run(app) {
            await VisitCategories(app);

            for (const [name, place, way] of [["BackButtonName", 0, "Alt+ArrowRight"],
                ["ForwardButtonName", 4, "Alt+ArrowLeft"]] as const) {
                await app.Step(`${name} to its end`, async () => {
                    for (let clicked = 0; clicked < 4; clicked++) {
                        await app.Click(Button(name));
                    }
                }, [Category, Entries(place)], [Focus, Words(name)],
                [() => Button(name)()?.getAttribute("aria-disabled"), "true"]);
                await app.Step("one more click changes nothing", () => app.Click(Button(name)),
                    [Category, Entries(place)], [Focus, Words(name)]);
                await app.Step("the shortcut", () => app.Press(way), [Category, Entries(place === 0 ? 1 : 3)]);
                await app.Step("and to the end again",
                    () => app.Press(place === 0 ? "Alt+ArrowLeft" : "Alt+ArrowRight"), [Category, Entries(place)]);
            }
        },
    },
    {
        Name: "the buttons of the mouse for back and forward act on the page in use",
        Engines: ["chromium"],

        /** Presses the side buttons of the mouse over the page. */
        async Run(app) {
            await VisitCategories(app);
            await app.Step("back", () => app.Click(() => Need(".docked-part"), { Button: "back" }),
                [Category, Entries(3)]);
            await app.Step("forward", () => app.Click(() => Need(".docked-part"), { Button: "forward" }),
                [Category, Entries(4)]);
        },
    },
    {
        Name: "a click on the category in use and a double click change its page once",

        /** Clicks categories twice. */
        async Run(app) {
            await VisitCategories(app);

            /** The name of the text of the category at the place. */
            function NameAt(place: number): string {
                return `${RandomizerCategories[place] ?? ""}CategoryName`;
            }

            await app.Step("a double click", () => app.DoubleClick(Button(NameAt(6))), [Category, Entries(6)]);
            await app.Step("one step back leads to the one before", () => app.Click(Button("BackButtonName")),
                [Category, Entries(4)]);
            await app.Step("a double click on back goes back twice", () => app.DoubleClick(Button("BackButtonName")),
                [Category, Entries(2)]);
        },
    },
    {
        Name: "the categories open by the keyboard, with a ring around the button and a mark at the open one",
        World: { HasContrast: true },

        /** Goes to a category by the Tab key. */
        async Run(app) {
            await VisitCategories(app);
            await app.Step("Tab", async () => {
                Button(`${RandomizerCategories[4]}CategoryName`)()?.focus();
                await app.Press("Tab");
            }, [Focus, Entries(5)], [HasRing, true]);
            await app.Step("Enter opens it and keeps the focus", () => app.Press("Enter"), [Category, Entries(5)],
                [Focus, Entries(5)], [Strip, "1*"], [MarkedCategories, Entries(5)]);
        },
    },
];