import type { IPoint } from "../../../../PalworldRandomizer.DomRenderer/UI/Shared/IPoint.ts";
import { Background, Contrast, IsReadable, LineContrast, Opacity } from "../page/Colors.ts";
import { FingerFaults } from "../page/FingerFaults.ts";
import { Found } from "../page/Found.ts";
import type { ITest } from "../page/ITest.ts";
import { MadeUpGerman } from "../page/Languages.ts";
import { LayoutFaults, LinesOf, TextsOf } from "../page/LayoutFaults.ts";
import { LeastWindow } from "../page/LeastWindow.ts";
import { Focus, HasRing, Main, NameOf, Need, ScrollPlace, Shown } from "../page/Looks.ts";
import { PreventsZoom } from "../page/PhoneZoom.ts";
import { ByFinger } from "../page/Press.ts";
import {
    CategoryPart, Description, DescriptionButton, IsInView, IsOn, OpenCategory, OpenRandomizer, RandomizerCategories,
    RowOf, SavedValue, Setting, SettingControls, SettingValue,
} from "../page/SettingRows.ts";
import { type TestApp, UsualTextSize } from "../page/TestApp.ts";
import { Words } from "../page/Texts.ts";
import { Frame, Rest, Stays, Still } from "../page/Waiting.ts";

/** How far a drag over a number goes, in pixels. */
const _numberDrag = 40;

/** What a drag that far to the right adds to the number. */
const _numberChange = 8;

/** How far a drag over a text goes, in pixels. */
const _textDrag = 110;

/** A setting with a long description that has a list, which is not disabled at a first start. */
const _long = "LevelScaleMode";

/** The text of the box with the focus, with its selected part in brackets. */
function Selected(): string {
    const box = document.activeElement;

    if (!(box instanceof HTMLInputElement)) {
        return "no text box";
    }

    const [start, end] = [box.selectionStart ?? 0, box.selectionEnd ?? 0];
    return `${box.value.slice(0, start)}[${box.value.slice(start, end)}]${box.value.slice(end)}`;
}

/** Whether the description of the setting shows whole: its button says so and has no symbol. */
function IsWhole(name: string): () => string {
    return () => {
        const button = DescriptionButton(name)();
        const extent = button?.querySelector(".open-symbol") === null ? "whole" : "cut";
        return `${button?.ariaExpanded ?? "no button"} ${extent}`;
    };
}

/** The number of long descriptions of the category that show whole. */
function WholeCount(): number {
    return Shown(".description-button[aria-expanded=true]", CategoryPart()).length;
}

/**
 * The names of the buttons of cut descriptions that do not stand behind the last letter in its line. Fails when the
 * category shows no such button.
 */
function StrayButtons(): string {
    const buttons = Shown(".description-button", CategoryPart());

    if (buttons.length === 0) {
        throw new Error("The page does not show the button of a cut description.");
    }

    return buttons.filter(button => {
        const text = button.closest(".long-description")?.firstChild;

        if (!(text instanceof Text)) {
            return true;
        }

        const last = LinesOf(text, text.length - 1).at(-1) ?? new DOMRect();
        const own = button.getBoundingClientRect();
        return own.left < last.right || Math.abs(own.top + own.bottom - last.top - last.bottom) > 4;
    }).map(NameOf).join(", ");
}

/** The place in the first line of the open description, at the distance from the start of the line. */
function LinePlace(name: string, distance: number): IPoint {
    const [text = new Text()] = TextsOf(Description(name)() ?? document.body);
    const { left, top, height } = LinesOf(text)[0] ?? new DOMRect();
    return { Left: Math.round(left) + distance, Top: Math.round(top + height / 2) };
}

/** What the user has set: the value of each control. */
function Values(): string {
    return SettingControls().map(control => control instanceof HTMLInputElement
        && control.matches(".switch, .option-button") ? control.checked : control.value).join(" ");
}

/** The controls at which the Tab key has to stop, in the order in which the eye reads them. */
function TabStops(): readonly HTMLElement[] {
    return Shown("input, select, button", CategoryPart()).filter(control => !control.matches(":disabled")
        && (!(control instanceof HTMLInputElement) || control.type !== "radio" || control.checked))
        .map(control => ({
            Control: control, Box: (control.closest(".long-description") ?? control).getBoundingClientRect(),
        }))
        .sort(({ Box: first }, { Box: second }) => first.bottom <= second.top ? -1 : second.bottom <= first.top ? 1
            : first.left - second.left).map(({ Control: control }) => control);
}

/** Whether the element is a text box in WebKit, which on Linux never scrolls to a text box that Tab reaches. */
function IsBoxInWebKit(element: Element): boolean {
    return "GestureEvent" in window && element.matches("input[type=text]");
}

/** The place of the element and that of the part that scrolls, for the text of a failure. */
function PlaceInMain(element: Element): string {
    const own = element.getBoundingClientRect();
    const area = Main().getBoundingClientRect();
    return `${String(own.top)} to ${String(own.bottom)} in ${String(area.top)} to ${String(area.bottom)}`;
}

/** The disabled texts, values, switches and bars that the user could not read or tell apart from the page. */
function FaintParts(): string {
    const rows = Shown("[data-disabled=true]", CategoryPart());
    const texts = rows.flatMap(TextsOf).map(text => text.parentElement).filter(element => element !== null);
    const boxes = rows.flatMap(row => Shown(".number-box, .select-box", row));
    const lines = rows.flatMap(row => Shown(".switch", row));
    const bars = rows.flatMap(row => Shown(".weight-bar > div", row));
    return [
        ...[...texts, ...boxes].filter(element => !IsReadable(element)
            || Opacity(element) !== 1).map(element => element.textContent || NameOf(element)),
        ...lines.filter(line => Contrast(getComputedStyle(line).borderTopColor,
            Background(line.parentElement ?? line)) < LineContrast)
            .map(NameOf),
        ...bars.filter(bar => Contrast(Background(bar), Background(bar.parentElement ?? bar)) < LineContrast)
            .map(bar => bar.className),
    ].slice(0, 5).join(", ");
}

/** Fails when a finger cannot hit a control of the app. Small controls and cut texts are details. */
async function CheckCategory(app: TestApp, name: string): Promise<void> {
    await app.Step(`a finger hits each control: ${name}`, null, [() => FingerFaults("#app"), ""]);
    await app.Detail(`the looks: ${name}`, null, [() => FingerFaults("#app", true), ""], [LayoutFaults, ""]);
}

/**
 * The tests of the page with the settings of the randomizer. A test of the logic has no layout, selects no text and
 * gets no drag of an engine, so it cannot show what a pointer does to a number, a text or a row.
 */
export const RandomizerTests: readonly ITest[] = [
    {
        Name: "a number is selected whole after a click, a key, a label and a drag, so that typing replaces it",
        World: { Size: [1200, 800] },

        /** Types and drags the two ends of a range. */
        async Run(app) {
            await OpenRandomizer(app, "SpawnGroupSettings");
            const [least, greatest] = [Setting("GroupMin", "Minimum"), Setting("GroupMin", "Maximum")];
            await app.Step("a click that ends the entry in another box", async () => {
                await app.Click(least);
                await app.Type("5");
                await app.Click(greatest);
            }, [Selected, "[5]"], [SavedValue(app, "GroupMin"), "5"]);
            await app.Step("typing", async () => {
                await app.Type("8");
                await app.Press("Enter");
            }, [Selected, "[8]"], [SavedValue(app, "GroupMax"), "8"]);
            await app.Step("the arrow keys", () => app.Press("ArrowUpx3 ArrowDown"), [Selected, "[10]"]);
            await app.Step("nothing is selected during a drag", () => app.Grab(least, () => app.By(_numberDrag, 0)),
                [Selected, "13[]"], [SavedValue(app, "GroupMin"), "5"]);
            await app.Step("the release", () => app.Drop(), [Selected, "[13]"], [SavedValue(app, "GroupMin"), "13"]);
            await app.Step("Escape during a drag back", async () => {
                await app.Grab(least, () => app.By(-_numberDrag, 0));
                await app.Press("Escape");
            }, [SettingValue("GroupMin", "Minimum"), "13"]);
            await app.Step("the release after it", () => app.Drop(), [Selected, "[13]"]);
            await app.Step("a text of letters counts as nothing", async () => {
                await app.Type("ab");
                await app.Press("Enter");
            }, [Selected, "[13]"]);
            await app.Step("a number over the limit", async () => {
                await app.Type("500");
                await app.Press("Tab");
            }, [SettingValue("GroupMin", "Minimum"), "99"]);
            await OpenCategory(app, "IndividualCountMultiplier");
            await app.Step("a click on the name of the row", () =>
                app.Click(() => RowOf("FieldCount").querySelector(".setting-label")),
            [() => Selected() === `[${SettingValue("FieldCount")() ?? ""}]`, true]);
        },
    },
    {
        Name: "a number that was typed counts before the drag of another one",
        World: { Size: [1200, 800] },

        /** Types into one end of the range and drags the other one at once. */
        async Run(app) {
            await OpenRandomizer(app, "SpawnGroupSettings");
            await app.Step("a drag of the maximum", async () => {
                await app.Click(Setting("GroupMin", "Minimum"));
                await app.Type("10");
                await app.Drag(Setting("GroupMin", "Maximum"), () => app.By(20, 0));
            }, [SavedValue(app, "GroupMin"), "10"], [SavedValue(app, "GroupMax"), "13"], [Selected, "[13]"]);
            await app.Step("a drag of the minimum", async () => {
                await app.Click(Setting("GroupMin", "Maximum"));
                await app.Type("20");
                await app.Drag(Setting("GroupMin", "Minimum"), () => app.By(-20, 0));
            }, [SavedValue(app, "GroupMax"), "20"], [SavedValue(app, "GroupMin"), "7"], [Selected, "[7]"]);
        },
    },
    {
        Name: "a finger drags a number sideways, scrolls the page up and down over it, and taps it to type",
        HasTouch: true,
        Engines: ["chromium"],
        World: { Size: [390, 700] },

        /** Uses a number and a switch by a finger. */
        async Run(app) {
            await OpenRandomizer(app, "IndividualCountMultiplier", ByFinger(app));
            const count = Setting("FieldCount");
            const value = SettingValue("FieldCount");
            const first = Number(value());
            await app.Step("a drag to the right", async () => {
                count()?.scrollIntoView({ block: "center" });
                await app.Touch(count, () => app.By(_numberDrag, 0));
            }, [value, first + _numberChange], [SavedValue(app, "FieldCount"), undefined]);
            await app.Step("the release keeps it and gives no focus", () => app.LiftFinger(),
                [SavedValue(app, "FieldCount"), first + _numberChange],
                [() => document.activeElement === count(), false]);
            const place = ScrollPlace();
            await app.Step("a finger that goes up scrolls", async () => {
                await app.Touch(count);
                await app.PullFinger(() => app.By(4, -60), () => app.By(0, -60));
                await app.LiftFinger();
                await Still(ScrollPlace);
            }, [() => ScrollPlace() > place + 40, true]);
            await Stays(value, String(first + _numberChange));
            await app.Step("a tap selects the number", () => app.Tap(count),
                [Selected, `[${String(first + _numberChange)}]`],
                [() => PreventsZoom(Found(count, "the number")), true]);
            await app.Step("typing", async () => {
                await app.Type("57");
                await app.Press("Enter");
            }, [SavedValue(app, "FieldCount"), 57]);
            await app.Step("a tap on a switch", async () => {
                await OpenCategory(app, "AdditionalSettings", ByFinger(app));
                await app.Tap(Setting("NightOnly"));
            }, [IsOn("NightOnly"), false]);
            await app.Step("a tap on its name", () => app.Tap(() => RowOf("NightOnly").querySelector(".setting-label")),
                [IsOn("NightOnly"), true]);
        },
    },
    {
        Name: "a pen drags a number and taps it to type",
        Engines: ["chromium"],
        World: { Size: [900, 700] },

        /** Uses a number by a pen. */
        async Run(app) {
            await OpenRandomizer(app, "IndividualCountMultiplier");
            const value = SettingValue("FieldCount");
            const first = Number(value());
            let kind = "none";

            /** Notes what the event says about its pointer. */
            function Note(event: PointerEvent): void {
                kind = event.pointerType;
            }

            window.addEventListener("pointerdown", Note, { once: true });
            app.TakePen();
            await app.Step("a drag", () => app.Drag(Setting("FieldCount"), () => app.By(_numberDrag, 0)),
                [value, first + _numberChange], [() => kind, "pen"]);
            await app.Step("a tap", () => app.Click(Setting("FieldCount")),
                [Selected, `[${String(first + _numberChange)}]`]);
        },
    },
    {
        Name: "no click and no key changes a disabled setting, which stays readable",
        World: { Size: [1200, 800] },

        /** Disables settings of each kind and uses them. */
        async Run(app) {
            await OpenRandomizer(app, "SpawnGroupSettings");
            await app.Step("another option disables numbers and switches", () => app.Click(Setting("GroupVanilla")),
                [() => Setting("GroupMin", "Minimum")()?.disabled, true],
                [() => Setting("MultiBoss")()?.disabled, true]);
            await app.Detail("they stay readable", null, [FaintParts, ""]);
            const before = Values();
            await app.Step("a click on each kind and on its name", async () => {
                for (const control of [Setting("GroupMin", "Minimum"), Setting("MultiBoss")]) {
                    await app.ClickDead(control);
                    await app.ClickDead(() => control()?.labels?.[0] ?? control());
                }
            });
            await Stays(Values, before);
            await OpenCategory(app, "Probability");
            await app.Step("the other weights disable a dropdown and the bars", () =>
                app.Click(Setting("WeightTypeUniform")), [() => Setting("WeightCustomMode")()?.disabled, true],
            [() => Shown("[data-disabled=true] .weight-bar > div", CategoryPart()).length > 5, true]);
            await app.Detail("they stay readable too", null, [FaintParts, ""]);
            const chances = Values();
            await app.Step("the Tab key goes past them", async () => {
                Setting("WeightTypeUniform")()?.focus();
                await app.Press("Tabx9");
            }, [() => document.activeElement?.matches(":disabled"), false]);
            await Stays(Values, chances);
        },
    },
    {
        Name: "a contrast theme tells apart what is on, off and disabled",
        World: { HasContrast: true, Size: [1200, 900] },

        /** Compares the colors of the controls. */
        async Run(app) {
            /** The color of the system as the page gets it. */
            function ColorOf(name: string): string {
                const probe = document.createElement("i");
                probe.style.color = name;
                document.body.append(probe);
                const { color } = getComputedStyle(probe);
                probe.remove();
                return color;
            }

            const [gray, chosen] = [ColorOf("GrayText"), ColorOf("Highlight")];

            /** The colors of the control of the setting. */
            function LookOf(name: string): string {
                const control = Found(Setting(name), `the control of ${name}`);
                const { borderTopColor, backgroundColor } = getComputedStyle(control);
                return [borderTopColor, backgroundColor, getComputedStyle(control, "::before").backgroundColor]
                    .join(" ");
            }

            await OpenRandomizer(app, "SpawnGroupSettings");
            await app.Step("a switch looks different when it is on", null,
                [() => LookOf("MultiBoss") === LookOf("MixHumanAndPal"), false]);
            await app.Detail("so does an option, and none of them is gray", null,
                [() => LookOf("GroupVanilla") === LookOf("GroupRandom"), false],
                [() => ["MultiBoss", "GroupVanilla"].some(name => LookOf(name).startsWith(gray)), false]);
            await app.Detail("disabled rows have the gray of the theme", () => app.Click(Setting("GroupVanilla")),
                [() => ["MultiBoss", "GroupMin"].map(name =>
                    getComputedStyle(RowOf(name).querySelector(".setting-label") ?? RowOf(name)).color === gray).join(),
                "true,true"], [() => getComputedStyle(RowOf("StartSheepBall")).color === gray, false],
                [() => LookOf("MultiBoss").startsWith(gray), true],
                [() => LookOf("MultiBoss") === LookOf("MixHumanAndPal"), false]);

            /** The colors of the bars of the shares. */
            function BarColors(): string {
                return [...new Set(Shown(".weight-bar > div", CategoryPart())
                    .map(bar => getComputedStyle(bar).backgroundColor))].join();
            }

            await app.Detail("the bars have the color of what is chosen", () => OpenCategory(app, "Probability"),
                [BarColors, chosen]);
            await app.Detail("and are gray when they do not count", () => app.Click(Setting("WeightTypeUniform")),
                [BarColors, gray]);
        },
    },
    {
        Name: "Tab stops at each control in the order of the page, shows it with a ring, and keys change it",
        World: { Size: [1000, 500], HasContrast: true },

        /** Goes through two categories by the keyboard alone. */
        async Run(app) {
            const unseen: string[] = [];
            await OpenRandomizer(app, "LevelAdjustment");

            for (const category of ["LevelAdjustment", "AreaGroupType"]) {
                await OpenCategory(app, category);
                const stops = TabStops();
                await app.Step(`the main part of ${category}`, async () => {
                    Main().focus();
                    await Frame();
                }, [() => stops.length > 3, true]);

                for (const stop of stops) {
                    await app.Step(`Tab to ${NameOf(stop)}`, () => app.Press("Tab"),
                        [() => document.activeElement === stop || Focus(), true], [HasRing, true]);

                    if (!stop.matches(".description-button") && !IsBoxInWebKit(stop) && !IsInView(stop)) {
                        await Rest();
                        unseen.push(...IsInView(stop) ? [] : [`${NameOf(stop)} ${PlaceInMain(stop)}`]);
                    }
                }
            }

            await app.Step("each of them was in view", null, [() => unseen.join(", "), ""]);

            await app.Step("the keys choose another option", async () => {
                Setting("MethodFull")()?.focus();
                await app.Press("ArrowDown");
            }, [IsOn("MethodCustomSize"), true], [Focus, Words("MethodCustomSizeSettingName")]);
            await app.Step("Space", async () => {
                Setting("VanillaPlus")()?.focus();
                await app.Press("Space");
            }, [IsOn("VanillaPlus"), true]);
            await app.Step("Shift+Tab leaves the category at its start", async () => {
                TabStops()[0]?.focus();
                await app.Press("Shift+Tab");
            }, [() => document.activeElement === Main(), true]);
        },
    },
    {
        Name: "a click on a long description shows it whole, and a drag over it selects its text",
        World: { Size: [900, 700] },

        /** Opens and cuts descriptions by the mouse. */
        async Run(app) {
            await OpenRandomizer(app, "LevelAdjustment");
            const before = Values();
            await app.Step("each is cut at first", null, [WholeCount, 0], [IsWhole(_long), "false cut"]);
            await app.Step("a click on the button", () => app.Click(DescriptionButton(_long)),
                [IsWhole(_long), "true whole"], [WholeCount, 1],
                [() => (Description(_long)()?.querySelectorAll("li").length ?? 0) > 1, true]);
            await app.Step("a drag selects a part of the text", async () => {
                await app.Drag(() => LinePlace(_long, 4), () => LinePlace(_long, _textDrag));
            }, [() => String(getSelection()).length > 5, true], [IsWhole(_long), "true whole"]);
            await app.Step("a click on the selected text cuts it", () =>
                app.Click(() => LinePlace(_long, _textDrag / 2)), [IsWhole(_long), "false cut"]);
            await app.Step("a double click counts once", () => app.DoubleClick(DescriptionButton(_long)),
                [IsWhole(_long), "true whole"]);
            await Stays(WholeCount, 1);
            await app.Step("it is still open after another category", async () => {
                await OpenCategory(app, "Probability");
                await OpenCategory(app, "LevelAdjustment");
            }, [IsWhole(_long), "true whole"]);
            await app.Step("that of a disabled row opens too", () => app.Click(DescriptionButton("ForceAddLevel")),
                [() => RowOf("ForceAddLevel").dataset.disabled, "true"], [WholeCount, 2]);
            await app.Step("no setting changed", null, [Values, before]);
        },
    },
    {
        Name: "the page brings the button of a description into view when the description gets shorter",
        World: { Size: [1400, 420] },

        /** Cuts a description whose start lies above the window, by the mouse and by a key. */
        async Run(app) {
            await OpenRandomizer(app, "Probability");
            const button = DescriptionButton("WeightCustomMode");

            /** The box of the description. */
            function DescriptionBox(): DOMRect {
                return Found(Description("WeightCustomMode"), "the description of WeightCustomMode")
                    .getBoundingClientRect();
            }

            /** Clicks into the last line of the open description. */
            function ClickEnd(): Promise<void> {
                const { left, bottom } = Need(".long-description:has([aria-expanded=true])").getBoundingClientRect();
                return app.Click({ Left: Math.round(left + 30), Top: Math.round(bottom - 10) });
            }

            for (const [way, cut] of [["the mouse", ClickEnd],
                ["Enter", async () => {
                    button()?.focus({ preventScroll: true });
                    await app.Press("Enter");
                }]] as const) {
                await app.Step(`the description opens, by ${way}`, async () => {
                    button()?.scrollIntoView({ block: "center" });
                    button()?.focus();
                    await app.Press("Enter");
                }, [IsWhole("WeightCustomMode"), "true whole"]);
                await app.Step("its start lies above the window", async () => {
                    Main().scrollTop += DescriptionBox().bottom - Main().getBoundingClientRect().top - 40;
                    await Frame();
                }, [() => DescriptionBox().top < Main().getBoundingClientRect().top, true]);
                await app.Step(`the cut by ${way}`, cut, [IsWhole("WeightCustomMode"), "false cut"]);
                await app.Detail("its button is in view", null, [() => IsInView(button() ?? document.body), true]);
            }
        },
    },
    {
        Name: "the button of a cut description stands behind the last word at each width of the window",
        HasOnlyDetails: true,

        /** Makes the window narrow in steps. */
        async Run(app) {
            await OpenRandomizer(app, "LevelAdjustment");

            for (const width of [1000, 870, 740, 610, 480, 350]) {
                await app.Resize(width, 700);
                await app.Detail(`a window ${String(width)} pixels wide`, null, [StrayButtons, ""]);
            }
        },
    },
    {
        Name: "a finger hits each control of the randomizer on a phone, where nothing is cut",
        HasTouch: true,
        World: { Size: [360, 640], TextSize: 24, HasContrast: true },

        /** Opens each category and a long description. */
        async Run(app) {
            await OpenRandomizer(app, "AreaSelections");

            for (const category of RandomizerCategories) {
                await app.Step(category, () => OpenCategory(app, category));
                await CheckCategory(app, category);
            }

            await app.Step("a tap opens a description", async () => {
                await OpenCategory(app, "LevelAdjustment");
                DescriptionButton(_long)()?.scrollIntoView({ block: "center" });
                await app.Tap(DescriptionButton(_long));
            }, [IsWhole(_long), "true whole"]);
            await app.Detail("the open description", null, [LayoutFaults, ""]);
            await app.Step("a tap on its text cuts it", () => app.Tap(() => LinePlace(_long, _textDrag)),
                [IsWhole(_long), "false cut"]);
        },
    },
    {
        Name: "each category of the randomizer is in reach in the smallest window with large text",
        World: { Size: LeastWindow, TextSize: 32, Host: "Windows" },

        /** Opens each category in the small window, and for the details in a wide one in the other language. */
        async Run(app) {
            await OpenRandomizer(app, "AreaSelections");

            for (const category of RandomizerCategories) {
                await OpenCategory(app, category);
                await app.Step(`a click hits each control: ${category}`, null, [() => FingerFaults("#app"), ""]);
                await app.Detail(`${category} in the smallest window`, null, [LayoutFaults, ""]);
            }

            await app.Detail("a wide window in German", async () => {
                await app.Resize(1440, 900);
                await app.SetTextSize(UsualTextSize);
                await app.ChooseLanguage(MadeUpGerman);
            }, [() => document.documentElement.lang, "de"]);

            for (const category of RandomizerCategories) {
                await app.Detail(`${category} in German`, () => OpenCategory(app, category), [LayoutFaults, ""]);
            }
        },
    },
];