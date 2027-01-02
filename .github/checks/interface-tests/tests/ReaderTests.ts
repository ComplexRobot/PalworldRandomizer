import type { ITest } from "../page/ITest.ts";
import { LanguageCount, MadeUpGerman } from "../page/Languages.ts";
import { Button, Page, PageButton, Shown, Tab } from "../page/Looks.ts";
import { CategoryLines, Difference, PageLines } from "../page/ReaderLines.ts";
import { OpenCategory, RandomizerCategories } from "../page/SettingRows.ts";
import type { TestApp } from "../page/TestApp.ts";
import { Words } from "../page/Texts.ts";
import { See } from "../page/Waiting.ts";

/** Fails unless a screen reader gets the lines of the page, no fewer and no more. */
async function CheckLines(app: TestApp, name: string, wanted: readonly string[]): Promise<void> {
    const read = await app.Read();
    await app.Step(`what a reader gets of ${name}`, null, [() => Difference(read, wanted), ""]);
}

/**
 * The tests of what a screen reader gets. An engine makes its names and roles from the elements and the style sheets,
 * which a test of the logic leaves out.
 */
export const ReaderTests: readonly ITest[] = [
    ...["NewTab", "RandomizerGenerate", "SpawnEditor", "Settings"].map((page): ITest => ({
        Name: `a screen reader gets the role and the name of each control on the page ${page}`,

        /** Reads the page. */
        async Run(app) {
            if (page !== "NewTab") {
                await app.Jump(PageButton(page));
                await See(() => Shown(".panel-title", Page()).length > 0, true);
            }

            await CheckLines(app, page, PageLines(page));
        },
    })),
    {
        Name: "a screen reader gets the role and the name of each setting of the randomizer",

        /** Reads each category. */
        async Run(app) {
            await app.Jump(PageButton("RandomizerSettings"));
            await See(() => Shown(".randomizer-category", Page()).length, 1);

            for (const category of RandomizerCategories) {
                await OpenCategory(app, category);
                await CheckLines(app, category, [...CategoryLines(category),
                    ...category === "AreaSelections" ? [] : [`button ${Words("BackButtonName")}`,
                        `button ${Words("ForwardButtonName")}`]]);
            }
        },
    },
    {
        Name: "a screen reader gets the rows of the open menus",

        /** Reads the menu of a tab and the list of the languages. */
        async Run(app) {
            await app.OpenMenu(Tab(1));
            const menu = await app.Read();
            await app.Step("the menu of a tab", null, [() => menu.filter(line => /^menuitem .+/.test(line)).length
                === Shown(".pop-up .pop-up-row").length, true],
            [() => menu.some(line => line.startsWith(`menuitem ${Words("DockTabLeftRowName")}`)), true]);
            await app.Press("Escape");
            await app.Click(Button("LanguageButtonName"));
            const list = await app.Read();
            await app.Step("the languages", null,
                [() => list.filter(line => line.startsWith("menuitemradio ")).length, LanguageCount],
                [() => list.includes(`menuitemradio ${MadeUpGerman}`), true]);
        },
    },
];