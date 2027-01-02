import { LiesInWindow } from "../page/Boxes.ts";
import { Found } from "../page/Found.ts";
import type { ITest } from "../page/ITest.ts";
import { WindowCuts } from "../page/LayoutFaults.ts";
import { Button, Count, CutTitles, Need, PageButton, Plus, Shown, Strip, Tab } from "../page/Looks.ts";
import { UsualTextSize } from "../page/TestApp.ts";

/** The sizes of texts and symbols in pixels at the usual text size, by their selectors. */
const _fontSizes = {
    ".tab-title": 13, ".tab .symbol": 16, ".search-box": 13, ".page-button-title": 17, ".page-button-description": 12,
    ".page-button > .symbol": 28,
} as const;

/** The heights of parts in pixels at the usual text size, by their selectors. */
const _heights = { ".tab": 40, ".close-tab": 18, ".strip-end": 46, ".flag": 15, ".status-bar": 26 } as const;

/** The sizes that the app gives its texts and parts. */
function Sizes(): string {
    return [...Object.keys(_fontSizes).map(name => Number.parseFloat(getComputedStyle(Need(name)).fontSize)),
        ...Object.keys(_heights).map(name => Need(name).getBoundingClientRect().height)]
        .map(size => Math.round(size * 10) / 10).join(" ");
}

/** The wanted sizes, times the share. */
function WantedSizes(share: number): string {
    return [...Object.values(_fontSizes), ...Object.values(_heights)].map(size => size * share).join(" ");
}

/**
 * The tests of the text size of the browser and of small windows. A test of the logic has no layout, so it cannot show
 * the size of a text, what is cut, and what covers what.
 */
export const TextSizeTests: readonly ITest[] = [
    {
        Name: "each text and part grows with the text size of the browser",

        /** Changes the text size in the settings of the browser, where the driver can, and then by the page. */
        async Run(app) {
            await app.Step("the usual size", null, [Sizes, WantedSizes(1)]);

            if (await app.SetBrowserTextSize(24)) {
                await app.Step("the size that the user set in the browser", null, [Sizes, WantedSizes(1.5)]);
                await app.SetBrowserTextSize(UsualTextSize);
            }

            await app.Step("the double size", () => app.SetTextSize(32), [Sizes, WantedSizes(2)]);
        },
    },
    {
        Name: "nothing on the New Tab page and in the list of the languages is cut on a phone and with large text",
        HasOnlyDetails: true,
        World: { Size: [360, 640], Language: "de" },

        /** Reads the page, and then the open list, in three windows. */
        async Run(app) {
            for (const [place, width, height, size] of [["a phone", 360, 640, UsualTextSize],
                ["a phone with large text", 360, 640, 32], ["a wide window with large text", 1280, 800, 32]] as const) {
                await app.Resize(width, height);
                await app.SetTextSize(size);
                await app.Detail(`the page in ${place}`, null, [WindowCuts, ""]);
                await app.Step(`the list in ${place}`, () => app.Click(Button("LanguageButtonName")),
                    [Count(".pop-up"), 1]);
                await app.Detail(`the texts of the list in ${place}`, null, [WindowCuts, ""],
                    [LiesInWindow(".pop-up"), true]);
                await app.Press("Escape");
            }
        },
    },
    {
        Name: "two tabs whose titles begin alike show them whole",
        HasOnlyDetails: true,
        World: { Size: [1280, 720] },

        /** Opens both pages of the randomizer. */
        async Run(app) {
            await app.Jump(PageButton("RandomizerSettings"));
            await app.Click(Plus);
            await app.Step("both pages", () => app.Jump(PageButton("RandomizerGenerate")), [Strip, "1 2*"]);
            await app.Detail("their titles", null, [CutTitles, ""]);
            ["Pal-Spawn-Randomizer: Einstellungen", "Pal-Spawn-Randomizer: Erzeugen"].forEach((title, place) => {
                const text = Shown(".tab-title")[place]?.firstChild;

                if (text instanceof Text) {
                    text.data = title;
                }
            });
            await app.Detail("titles as long as those in German", null, [CutTitles, ""]);
        },
    },
    {
        Name: "the buttons at the end of the strip cover no tab at a small text size",
        World: { Size: [1280, 700] },

        /** Fills the first row at two small sizes. */
        async Run(app) {
            await app.Click(Plus);
            await app.Click(Plus);

            for (const size of [12, 9]) {
                await app.SetTextSize(size);
                await app.Resize(1280, 700);
                const end = Found(Tab(3), "the third tab").getBoundingClientRect().right;
                const buttons = Need(".strip-end").getBoundingClientRect().width;
                await app.Resize(Math.ceil(end + buttons + 1), 700);
                await app.Step(`the text size ${String(size)}`, null, [() => {
                    const tab = Found(Tab(3), "the third tab").getBoundingClientRect();
                    const place = Need(".strip-end").getBoundingClientRect();
                    return tab.top >= place.bottom || tab.right <= place.left + 1;
                }, true]);
            }

            await app.SetTextSize(UsualTextSize);
        },
    },
];