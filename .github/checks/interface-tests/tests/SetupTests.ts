import { Contains, WindowBox } from "../page/Boxes.ts";
import { FingerFaults } from "../page/FingerFaults.ts";
import { type ITest, WithContrast } from "../page/ITest.ts";
import { LayoutFaults, TextsOf } from "../page/LayoutFaults.ts";
import { LeastWindow } from "../page/LeastWindow.ts";
import { Focus, HasRing, Named, Need, Page, Plus, Shown, ShownAs, TextOf } from "../page/Looks.ts";
import { Middle } from "../page/Points.ts";
import { GamePaths, GameVersion, type TestApp } from "../page/TestApp.ts";
import { Words } from "../page/Texts.ts";
import { Rest } from "../page/Waiting.ts";

/** Opens the page with Setup. */
export async function OpenSetup(app: TestApp,
    press = (target: () => HTMLElement | null) => app.Jump(target)): Promise<void> {
    await app.Step("Setup", () => press(Named(Words("SettingsPageName"), "button")),
        [() => Shown(".setup", Page()).length, 1]);
}

/** A look for the control with the label. */
function Labeled(name: string): () => HTMLSelectElement | HTMLTextAreaElement | null {
    return () => {
        const control = Named(Words(name), "select, textarea")();
        return control instanceof HTMLSelectElement || control instanceof HTMLTextAreaElement ? control : null;
    };
}

/** Selects the text in the box of the date format. */
function SelectFormat(): void {
    const box = Labeled("FileDateFormatName")();

    if (box instanceof HTMLTextAreaElement) {
        box.select();
    }
}

/** A look for the text in the control with the label. */
function Value(name: string): () => string | undefined {
    return () => Labeled(name)()?.value;
}

/** The box of the game file. */
function FileBox(name: string): HTMLElement {
    return Need(`[data-game-file=${name}]`, Page());
}

/** How the box of the file looks: whether it glows and whether it has a dashed line, or lines in a contrast theme. */
function BoxLook(name: string): string {
    const { boxShadow, outlineStyle } = getComputedStyle(FileBox(name));
    return `${boxShadow === "none" ? "" : "glow "}${outlineStyle}`;
}

/** The text boxes of the dates that hide a part of their text. */
function CutBoxes(): string {
    return ShownAs(HTMLTextAreaElement, ".dates textarea", Page()).filter(box =>
        box.scrollWidth > box.clientWidth + 1 || box.scrollHeight > box.clientHeight + 1).map(box => box.value).join();
}

/** The words in the list of the letters that stand in two lines, and the number of its columns. */
function Letters(): string {
    const list = Need(".date-letters", Page());
    const range = document.createRange();
    const split = TextsOf(list).flatMap(text => [...text.data.matchAll(/\S+/g)].filter(({ 0: word, index }) => {
        range.setStart(text, index);
        range.setEnd(text, index + word.length);
        return new Set([...range.getClientRects()].map(part => part.top)).size > 1;
    }).map(([word]) => word));
    const columns = new Set([...list.querySelectorAll("dt, dd")].map(part => part.getBoundingClientRect().left)).size;
    return `${split.join()} ${String(columns)}${list.scrollWidth > list.clientWidth ? " too wide" : ""}`;
}

/** Types a date format that is not good. */
export async function TypeBadFormat(app: TestApp,
    press: (target: () => HTMLElement | null) => Promise<void>): Promise<void> {
    await app.Step("a bad date format", async () => {
        await press(Labeled("FileDateFormatName"));
        SelectFormat();
        await app.Type("HH:mm");
        await app.Press("Enter");
    }, [() => Shown(".dates .warning-button", Page()).length, 1]);
    await app.Detail("the boxes of the dates show their whole texts", null, [CutBoxes, ""]);
}

/**
 * The tests of the category Setup. A test of the logic has no layout, no pointer and no theme, so it cannot show what a
 * click hits, where the focus goes, and which box the eye finds.
 */
export const SetupTests: readonly ITest[] = [
    {
        Name: "the examples follow each choice for dates, and the next start still has it",

        /** Chooses an order, a separator and a clock. */
        async Run(app) {
            await OpenSetup(app);
            await app.Step("the first form", null, [Value("DateExampleName"), "12/31/2026 5:08 PM"],
                [Value("FileNameExampleName"), "2026-12-31-17-08-09.csv"]);

            for (const [name, choice, example] of [["DateOrderName", "DayMonthYear", "31/12/2026 5:08 PM"],
                ["DateSeparatorName", "Hyphen", "31-12-2026 5:08 PM"],
                ["ClockName", "TwentyFourHours", "31-12-2026 17:08"]] as const) {
                await app.Step(choice, () => app.Choose(Labeled(name), choice), [Value("DateExampleName"), example]);
            }

            await app.Restart();
            await OpenSetup(app);
            await app.Step("the next start", null, [Value("DateExampleName"), "31-12-2026 17:08"]);
            await app.Step("the clock of the language again", () => app.Choose(Labeled("ClockName"), "SameAsLanguage"),
                [Value("DateExampleName"), "31-12-2026 5:08 PM"]);
        },
    },
    {
        Name: "a bad date format shows a warning that the mouse and the keys open, and the last good one stays",
        World: { Size: [390, 700] },

        /** Types a format with a colon. */
        async Run(app) {
            const warning = Words("RefusedCharacterText", ":");
            await OpenSetup(app);
            await TypeBadFormat(app, target => app.Click(target));

            /** The button of the warning. */
            function WarningButton(): HTMLElement | null {
                return Shown(".dates .warning-button", Page())[0] ?? null;
            }

            await app.Step("the file keeps its name", null, [Value("FileNameExampleName"), "2026-12-31-17-08-09.csv"],
                [() => WarningButton()?.ariaLabel, warning]);
            await app.Step("the mouse opens the message", () => app.Hover(WarningButton),
                [() => TextOf(Need(".warning-message")), warning],
                [() => Contains(WindowBox(), Need(".warning-message").getBoundingClientRect()), true]);
            await app.Step("a press on the message leaves it open", async () => {
                await app.Click(() => Need(".warning-message"));
                await Rest();
            }, [() => Shown(".warning-message").length, 1]);
            await app.Step("and closes it", () => app.Hover(Labeled("FileDateFormatName")),
                [() => Shown(".warning-message").length, 0]);
            await app.Step("the Tab key opens it", async () => {
                Labeled("FileDateFormatName")()?.focus();
                await app.Press("Tab");
            }, [Focus, warning], [HasRing, true], [() => Shown(".warning-message").length, 1]);
            await app.Step("the mouse comes and leaves", async () => {
                await app.Hover(WarningButton);
                await app.Hover(() => Shown(".dates h2", Page())[0] ?? null);
                await Rest();
            }, [Focus, warning], [() => Shown(".warning-message").length, 1]);
            await app.Step("Escape closes it", () => app.Press("Escape"), [() => Shown(".warning-message").length, 0]);
            await app.Step("a good format ends the warning", async () => {
                await app.Click(Labeled("FileDateFormatName"));
                SelectFormat();
                await app.Type("yyyy MM");
                await app.Press("Enter");
            }, [Value("FileNameExampleName"), "2026 12.csv"], [() => Shown(".dates .warning-button").length, 0]);
        },
    },
    {
        Name: "Setup of the desktop app shows all of it in a wide window and in the smallest one",
        HasOnlyDetails: true,
        World: { Size: [1280, 800], Host: "Windows" },

        /** Reads the page in each window. */
        async Run(app) {
            await OpenSetup(app);

            for (const [place, size] of [["a wide window", [1280, 800]],
                ["the smallest window", LeastWindow]] as const) {
                await app.Resize(size[0], size[1]);
                await app.Detail(`the page in ${place}`, null, [LayoutFaults, ""], [CutBoxes, ""], [Letters, " 3"]);
            }
        },
    },
    {
        Name: "the browser version has both buttons for each file in reach on a phone with large text",

        // The scroll bar of a browser on a computer takes 15 pixels that a phone leaves to the page.
        World: { Size: [375, 696], TextSize: 32 },

        /** Looks at Setup with the note about the files that the browser does not keep. */
        async Run(app) {
            await OpenSetup(app);
            await app.Step("both buttons", null, [() => ["Archive", "Mappings"]
                .map(name => Shown(".framed-button", FileBox(name)).length).join(), "2,2"],
            [() => FingerFaults(".setup"), ""]);
            await app.Detail("the page", null, [() => TextOf(Page()).includes(Words("UnkeptFilesText")), true],
                [LayoutFaults, ""], [CutBoxes, ""], [Letters, " 2"]);
        },
    },
    {
        Name: "Setup shows all of it in a contrast theme, without a border around the examples of dates",
        HasOnlyDetails: true,
        Engines: WithContrast,
        World: { HasContrast: true },

        /** Compares the borders with the color of the page. */
        async Run(app) {
            await OpenSetup(app);
            await app.Detail("the page", null, [LayoutFaults, ""]);
            await app.Detail("the borders", null, [() => Shown(".dates textarea", Page()).map(box =>
                getComputedStyle(box).borderTopColor === getComputedStyle(Need(".window")).backgroundColor).join(),
            "true,false,true"]);
        },
    },
    // A contrast theme takes the glow away, which marks the box without one. The steps are the same in both.
    ...[false, true].map((hasContrast): ITest => ({
        Name: `the eye finds the box that needs a file and the one under a drag${
            hasContrast ? " in a contrast theme" : ""}`,
        HasOnlyDetails: hasContrast,
        ...hasContrast ? { Engines: WithContrast } : {},
        World: { Game: null, HasContrast: hasContrast, Host: "Windows" },

        /** Holds a file over a box, drops it and drops the other one. */
        async Run(app) {
            const plain = "none";
            const needed = hasContrast ? "solid" : "glow none";
            const held = hasContrast ? "dashed" : "glow dashed";
            await app.Step("both boxes need a file at a first visit", null, [() => Shown(".setup").length, 1]);
            await app.Detail("their looks", null, [() => BoxLook("Archive"), needed],
                [() => BoxLook("Mappings"), needed]);
            await app.Detail("a file over the first box", () => app.Host.Drags.Move(Middle(FileBox("Archive"))),
                [() => BoxLook("Archive"), held], [() => BoxLook("Mappings"), needed]);
            await app.Detail("the file leaves the window", () => {
                app.Host.Drags.Leave();
            }, [() => BoxLook("Archive"), needed]);
            await app.Step("both files dropped at once", () =>
                app.Host.Drags.Drop(Middle(FileBox("Archive")), [GamePaths.Archive, GamePaths.Mappings]),
            [() => Plus().dataset.next, "true"]);
            await app.Detail("both boxes rest, and the plus shows that the user can go on", null,
                [() => BoxLook("Archive"), plain], [() => BoxLook("Mappings"), plain],
                [() => hasContrast || getComputedStyle(Plus()).boxShadow !== "none", true]);
            await app.Step("until a click on it", () => app.Click(Plus), [() => Plus().dataset.next, "false"]);
        },
    })),
    {
        Name: "nothing on Setup moves when the warning of a game file comes and goes",
        HasOnlyDetails: true,

        /** Compares the layout with and without a warning at many widths. */
        async Run(app) {
            /** The size of the box for the text and the place of the button below it, from the corner of Setup. */
            function Layout(): string {
                const corner = Need(".setup", Page()).getBoundingClientRect();
                const text = Need("textarea", FileBox("Archive")).getBoundingClientRect();
                const button = Need("button", FileBox("Mappings")).getBoundingClientRect();
                return [text.width, text.height, button.left - corner.left, button.top - corner.top]
                    .map(Math.round).join(" ");
            }

            /** The layout at each width. */
            async function Layouts(): Promise<readonly string[]> {
                const layouts: string[] = [];

                for (let width = 320; width <= 1_000; width += 60) {
                    await app.Resize(width, 800);
                    layouts.push(`${String(width)}: ${Layout()}`);
                }

                return layouts;
            }

            await OpenSetup(app);
            const before = await Layouts();
            await app.Step("the archive is gone", async () => {
                app.Host.Disk.Remove(GamePaths.Archive);
                await app.Click(Named(Words("TestFilesButtonName"), "button"));
            }, [() => Shown(".warning-button", FileBox("Archive")).length, 1]);
            const after = await Layouts();
            await app.Detail("the same places", null,
                [() => after.filter((layout, place) => layout !== before[place]).join(" | "), ""]);
            await app.Detail("the warning stands beside the text", null, [() => {
                const text = Need("textarea", FileBox("Archive")).getBoundingClientRect();
                const mark = Need(".warning-button", FileBox("Archive")).getBoundingClientRect();
                return mark.left >= text.right && mark.top >= text.top - 1 && mark.bottom <= text.bottom + 1;
            }, true]);
        },
    },
    {
        Name: "the messages of a first visit leave a way to each game file",
        Errors: 1,
        World: { Game: null, Size: [1000, 700] },

        /** Points at the button of each file beside three messages. */
        async Run(app) {
            await app.Step("Setup shows with a message for each file", null, [() => Shown(".setup", Page()).length, 1],
                [() => Shown(".toast").length, 2]);
            await app.Step("a third message", () => {
                app.MeetError("A made-up error.");
            }, [() => Shown(".toast").length, 3]);

            for (const file of ["Archive", "Mappings"]) {
                await app.Hover(() => Shown(".framed-button", FileBox(file))[0] ?? null);
                await app.Step(`the text box of ${file}`, null, [() => {
                    const { left, top, width, height } = Need("textarea", FileBox(file)).getBoundingClientRect();
                    return document.elementFromPoint(left + width / 8, top + height / 2)?.closest(".toast") === null;
                }, true]);
            }
        },
    },
    {
        Name: "the browser asks for the permission by a message and by a button on Setup",
        World: { AsksPermission: true, Size: [390, 700] },

        /** Allows the access. */
        async Run(app) {
            await app.Step("the message", null,
                [() => TextOf(Shown(".toast-title")[0]), Words("FilePermissionTitle")]);
            await app.Detail("it fits into a phone", null,
                [() => Contains(WindowBox(), Need(".toast").getBoundingClientRect()), true]);
            await app.Check();
            await OpenSetup(app);
            await app.Step("the button", () => app.Click(() => Shown("button", Need(".files-status"))[0] ?? null),
                [() => Shown(".toast").some(toast => TextOf(toast).includes(Words("FilePermissionTitle"))), false],
                [() => TextOf(Need(".files-status")).includes(GameVersion), true]);
        },
    },
];