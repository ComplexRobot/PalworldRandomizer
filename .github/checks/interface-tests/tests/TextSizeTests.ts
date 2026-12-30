import { Contains, WindowBox } from "../page/Boxes.ts";
import type { ITest } from "../page/ITest.ts";
import { WindowCuts } from "../page/LayoutFaults.ts";
import {
    Button, Count, CutTitles, Named, Need, PageButton, Plus, Shown, Strip, Tab,
} from "../page/Looks.ts";
import { Numbers } from "../page/Numbers.ts";
import { UsualTextSize } from "../page/TestApp.ts";
import { Words } from "../page/Texts.ts";
import { Rest, See } from "../page/Waiting.ts";

/** The sizes of texts and symbols in pixels at the usual text size, by their selectors. */
const _fontSizes = {
    ".tab-title": 13, ".tab .symbol": 16, ".search-box": 13, ".page-button-title": 17, ".page-button-description": 12,
    ".page-button > .symbol": 28,
} as const;

/** The heights of parts in pixels at the usual text size, by their selectors. */
const _heights = { ".tab": 40, ".close-tab": 18, ".strip-end": 46, ".flag": 15, ".status-bar": 26 } as const;

/** The most messages that the app shows at once. */
const _mostToasts = 10;

/** How often the wheel turns at most until a part scrolls. */
const _mostTurns = 60;

/** A message of many lines. */
const _longText = "A made-up error with a long text. ".repeat(12);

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

/** For each message whether the content of the window holds it whole, from the oldest one. */
function WholeToasts(): readonly boolean[] {
    const area = Need(".content").getBoundingClientRect();
    return Shown(".toast").map(toast => Contains(area, toast.getBoundingClientRect()));
}

/** Whether the window shows the title and the X of the newest message. */
function ShowsNewest(): boolean {
    const toast = Shown(".toast").at(-1);
    return [".toast-title", ".close-toast"].every(part =>
        Contains(WindowBox(), toast?.querySelector(part)?.getBoundingClientRect() ?? new DOMRect(-9)));
}

/**
 * The tests of the text size of the browser, of small windows and of messages. A test of the logic has no layout, so it
 * cannot show the size of a text, what covers what, and what the wheel scrolls.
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
            for (const [place, width, height, size] of [["a phone", 360, 640, 16],
                ["a phone with large text", 360, 640, 32], ["a wide window with large text", 1280, 800, 32]] as const) {
                await app.Resize(width, height);
                await app.SetTextSize(size);
                await app.Detail(`the page in ${place}`, null, [WindowCuts, ""]);
                await app.Step(`the list in ${place}`, () => app.Click(Named(Words("LanguageButtonName"), "button")),
                    [Count(".pop-up"), 1]);
                await app.Detail(`the texts of the list in ${place}`, null, [WindowCuts, ""],
                    [() => Contains(WindowBox(), Need(".pop-up").getBoundingClientRect()), true]);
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
                const end = Tab(3)()?.getBoundingClientRect().right ?? 0;
                const buttons = Need(".strip-end").getBoundingClientRect().width;
                await app.Resize(Math.ceil(end + buttons + 1), 700);
                await app.Step(`the text size ${String(size)}`, null, [() => {
                    const tab = Tab(3)()?.getBoundingClientRect() ?? new DOMRect();
                    const place = Need(".strip-end").getBoundingClientRect();
                    return tab.top >= place.bottom || tab.right <= place.left + 1;
                }, true]);
            }

            await app.SetTextSize(16);
        },
    },
    {
        Name: "of more messages than fit, the newest shows, the wheel reaches the oldest and nothing is cut",
        Errors: _mostToasts,
        World: { Size: [900, 600] },

        /** Has the page meet many errors. */
        async Run(app) {
            /** Whether the pointer reaches the page beside a message. */
            function LetsThrough(): boolean {
                return getComputedStyle(Need(".toast-stack")).pointerEvents === "none";
            }

            await app.Step("one message leaves the pointer to the page beside it", () => {
                app.MeetError(`${_longText}1`);
            }, [Count(".toast"), 1], [() => WholeToasts().join(), "true"], [LetsThrough, true]);
            await app.Step("many messages", () => {
                Numbers(_mostToasts - 1).forEach(place => {
                    app.MeetError(`${_longText}${String(place + 2)}`);
                });
            }, [Count(".toast"), _mostToasts], [() => WholeToasts().at(-1), true], [() => WholeToasts()[0], false],
            [LetsThrough, false]);
            await app.Step("the wheel goes up to the oldest one", () => app.Scroll(() => Shown(".toast").at(-1) ?? null,
                -20_000), [() => WholeToasts()[0], true]);

            for (const size of [16, 32]) {
                await app.Detail(`a phone with the text size ${String(size)}`, async () => {
                    await app.Resize(360, 640);
                    await app.SetTextSize(size);
                }, [WindowCuts, ""]);
            }
        },
    },
    {
        Name: "the wheel over a message scrolls its text and then a low window",
        World: { Size: [500, 260] },
        Errors: 2,

        /** Turns the wheel over a short message and a long one. */
        async Run(app) {
            const area = Need(".window");

            /** Whether the window is scrolled to its end. */
            function IsAtEnd(): boolean {
                return area.scrollTop > 0 && area.scrollTop >= area.scrollHeight - area.clientHeight - 1;
            }

            /**
             * Turns the wheel over the message until the look is true. An engine keeps the turns that follow each other
             * quickly at the part that the first one scrolled, so the hand goes on for a while.
             */
            async function TurnUntil(look: () => boolean): Promise<void> {
                await app.Hover(() => {
                    const { left, top, width } = Need(".toast").getBoundingClientRect();
                    return { Left: Math.round(left + width / 2), Top: Math.round(Math.max(top, 0) + 12) };
                });

                for (let turned = 0; turned < _mostTurns && !look(); turned++) {
                    await app.Wheel(1_000);
                    await Rest();
                }

                await See(look, true);
            }

            await app.Step("the window scrolls", () => {
                app.MeetError("Short.");
            }, [Count(".toast"), 1], [() => area.scrollHeight > area.clientHeight, true]);
            await app.Step("over a short one", () => TurnUntil(IsAtEnd));
            await app.Step("a message longer than the window", async () => {
                await app.Click(Button("CloseToastButtonName"));
                await app.Resize(400, 200);
                area.scrollTop = 0;
                app.MeetError(_longText);
            }, [Count(".toast"), 1]);
            await app.Step("its end shows", () => TurnUntil(() => {
                const stack = Need(".toast-stack");
                return stack.scrollHeight > stack.clientHeight && stack.scrollTop > 0;
            }));
            await app.Step("then the window scrolls", () => TurnUntil(IsAtEnd));
        },
    },
    {
        Name: "the title and the X of the newest message show in a window that is too low for it",
        World: { Size: [574, 95], Host: "Windows" },
        Errors: 2,

        /** Has the page meet a short and a long error. */
        async Run(app) {
            await app.Step("one message", () => {
                app.MeetError("Short.");
            }, [Count(".toast"), 1], [ShowsNewest, true]);
            await app.Step("a longer one after it", () => {
                app.MeetError(_longText);
            }, [Count(".toast"), 2], [ShowsNewest, true]);
        },
    },
];