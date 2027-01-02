import { Contains, IsNear, WindowBox } from "../page/Boxes.ts";
import { FingerFaults } from "../page/FingerFaults.ts";
import { Found } from "../page/Found.ts";
import type { ITest } from "../page/ITest.ts";
import { LanguageCount, MadeUpGerman } from "../page/Languages.ts";
import {
    Button, Count, Focus, HasRing, Need, Page, PageButton, Rows, Shown, ShownAs, Strip, TextOf, Toasts,
} from "../page/Looks.ts";
import { SetupFile } from "../page/SavedFiles.ts";
import type { TestApp } from "../page/TestApp.ts";
import { Words } from "../page/Texts.ts";

/** The button for the language. */
function LanguageButton(): HTMLElement | null {
    return Button("LanguageButtonName")();
}

/** The name of the file with the flag in the button. */
function FlagFile(): string | undefined {
    return LanguageButton()?.querySelector("img")?.src.split("/").pop();
}

/** The title of the selected tab. */
function SelectedTitle(): string {
    return TextOf(document.querySelector("[role=tab][aria-selected=true]"));
}

/** The place of the row with the focus in the open list, or -1. */
function FocusedRow(): number {
    return Shown(".pop-up .pop-up-row").findIndex(row => row === document.activeElement);
}

/** What is wrong with the open list: it leaves its button or the window, or lacks a flag. */
function ListFaults(): string {
    const list = Need(".pop-up").getBoundingClientRect();
    const button = Found(LanguageButton, "the button for the language").getBoundingClientRect();
    const seen = ShownAs(HTMLImageElement, ".pop-up img").filter(flag => Contains(list, flag.getBoundingClientRect()));
    const faults = {
        "not below its button": list.top < button.bottom,
        "leaves the window": !Contains(WindowBox(), list),
        "a flag is missing": seen.length < 3 || seen.some(flag => flag.naturalWidth === 0 || flag.clientWidth === 0),
    };
    return Object.entries(faults).filter(([, isFault]) => isFault).map(([fault]) => fault).join(", ");
}

/** Whether the open list ends where its button ends. */
function EndsAtButton(): boolean {
    return IsNear(Need(".pop-up").getBoundingClientRect().right,
        Found(LanguageButton, "the button for the language").getBoundingClientRect().right);
}

/** Whether the open list shows the row of the current language whole. */
function ShowsCurrent(): boolean {
    return Contains(Need(".pop-up").getBoundingClientRect(),
        Need(".pop-up [aria-checked=true]").getBoundingClientRect());
}

/** Opens the list by the mouse. */
async function OpenList(app: TestApp, name: string): Promise<void> {
    await app.Step(name, () => app.Click(LanguageButton), [Count(".pop-up"), 1]);
    await app.Detail(`the place of the list: ${name}`, null, [ListFaults, ""]);
}

/**
 * The tests of the languages. A test of the logic opens no popover of an engine, so it cannot show where the list lies,
 * which key goes to it, and that no text of the page stays behind.
 */
export const LanguageTests: readonly ITest[] = [
    {
        Name: "the keyboard alone opens the list of the languages, chooses one and comes back to the button",

        /** Goes through the list by the keys. */
        async Run(app) {
            LanguageButton()?.focus();
            await app.Step("Space opens it at the current language", () => app.Press("Space"), [FocusedRow, 0],
                [() => Rows().startsWith("*English | Espa\u00F1ol"), true]);
            await app.Detail("the place of the list", null, [ListFaults, ""]);

            for (const [key, place] of [["ArrowDown", 1], ["Tab", 2], ["Shift+Tab", 1], ["Shift+Tab", 0],
                ["Shift+Tab", LanguageCount - 1], ["Tab", 0]] as const) {
                await app.Step(key, () => app.Press(key), [FocusedRow, place], [HasRing, true]);
            }

            await app.Step("Escape closes it", () => app.Press("Escape"), [FocusedRow, -1],
                [Focus, Words("LanguageButtonName")]);
            await app.Step("Enter opens it again", () => app.Press("Enter"), [FocusedRow, 0]);
            await app.Step("Enter chooses German", () => app.Press("ArrowDownx4 Enter"),
                [() => document.documentElement.lang, "de"], [() => Focus() === Words("LanguageButtonName"), true]);
            await app.Step("the button has its flag", null, [FlagFile, "DE.png"]);
            await app.Step("Tab goes on to the settings, which Enter opens", () => app.Press("Tab Enter"),
                [() => SelectedTitle() === Words("SettingsPageName"), true], [Strip, "1 2*"]);
            await app.Check();
        },
    },
    {
        Name: "a click on another language changes the texts at once, and the next start still has it",

        /** Chooses the made-up German on a page with much text. */
        async Run(app) {
            await app.Step("a page", () => app.Jump(PageButton("RandomizerSettings")));
            await app.Step("German", () => app.ChooseLanguage(MadeUpGerman),
                [() => document.documentElement.lang, "de"],
                [() => SelectedTitle() === Words("RandomizerSettingsPageName"), true]);
            await app.Check();
            await app.Restart();
            await app.Step("the next start", null, [() => document.documentElement.lang, "de"]);
            await app.Check();
            await app.Step("a language without texts of its own shows English", () => app.ChooseLanguage("Polski"),
                [() => document.documentElement.lang, "en"], [FlagFile, "PL.png"]);
        },
    },
    {
        Name: "the list of the languages fits below its button and shows the current one in a low window",
        World: { Size: [1280, 1200], Language: "de" },

        /** Opens the list in windows of several sizes. */
        async Run(app) {
            await OpenList(app, "a high window has room for each row");
            await app.Detail("nothing scrolls", null, [EndsAtButton, true],
                [() => Need(".pop-up").scrollHeight <= Need(".pop-up").clientHeight, true]);
            await app.Step("a click beside it closes it", () => app.Click(() => Need(".search-box", Page())),
                [Count(".pop-up"), 0]);
            await app.Resize(1280, 340);
            await OpenList(app, "a low window");
            await app.Step("it scrolls", null,
                [() => Need(".pop-up").scrollHeight > Need(".pop-up").clientHeight, true]);
            await app.Detail("it shows the current language", null, [EndsAtButton, true], [ShowsCurrent, true]);
            await app.Press("Escape");
            app.LeaveOutPositionArea();
            await OpenList(app, "an older web view");
            await app.Detail("it ends there too", null, [EndsAtButton, true], [ShowsCurrent, true]);
            await app.Step("each language is in reach there", null, [() => FingerFaults(".pop-up"), ""]);
            await app.Press("Escape");
            await app.Resize(260, 1200);
            await OpenList(app, "a window narrower than the list needs at the left");
            await app.Step("each language is in reach in the narrow window", null, [() => FingerFaults(".pop-up"), ""]);
        },
    },
    {
        Name: "damaged settings show a message, and the app starts in English",
        World: { Files: { [SetupFile]: "{" }, Game: null },
        Errors: 1,

        /** Reads the message. */
        async Run(app) {
            await app.Step("the start", null, [() => Toasts().includes(Words("UnreadableSettingsTitle")), true],
                [() => TextOf(document.querySelector(".toast-stack"))
                    .includes(Words("UnreadableSettingsText", SetupFile)), true],
                [() => document.documentElement.lang, "en"]);
        },
    },
];