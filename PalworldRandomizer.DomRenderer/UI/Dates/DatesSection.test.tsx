import Assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { act, cleanup, render, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import EnglishTexts from "../../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import { StartApp } from "../GameFiles/TestStart.tsx";
import { AddPopovers } from "../PopUps/TestPopovers.ts";
import type { ISettings } from "../Settings/ISettings.ts";
import type { ISettingsCommands } from "../Settings/ISettingsCommands.ts";
import { SettingsCommands } from "../Settings/SettingsCommands.ts";
import { LanguagesOf, MemoryStorage } from "../Settings/TestSettings.ts";
import { AddLayout } from "../Shared/TestLayout.ts";
import { DatesSection } from "./DatesSection.tsx";
import { FirstDateSettings } from "./FirstDateSettings.ts";

/** Draws the section in English for new settings, which hold the changes, and returns them. */
function DrawSection(changes: Partial<ISettings> = {}): ISettingsCommands {
    const first: ISettings = { Language: "en", GameVersion: "", ...FirstDateSettings, ...changes };
    const settings = new SettingsCommands(first, MemoryStorage(), LanguagesOf("en", "de", "ja", "ko"), error => {
        Assert.fail(String(error));
    });
    render(<DatesSection Settings={settings} Texts={EnglishTexts} />);
    return settings;
}

/** Changes the language of the app. */
function ChangeLanguage(settings: ISettingsCommands, code: string): void {
    act(() => {
        settings.ChooseLanguage(code);
    });
}

/** The dropdown with the label. */
function Dropdown(label: string): HTMLSelectElement {
    return screen.getByRole("combobox", { name: label });
}

/** The chosen texts of the dropdowns for the order, the separator and the clock. */
function Chosen(): readonly (string | undefined)[] {
    return ["Order of day, month and year", "Separator in dates", "Clock"]
        .map(label => Dropdown(label).selectedOptions[0]?.textContent);
}

/** The texts of all choices of the dropdown with the label, in its order. */
function ChoicesOf(label: string): readonly string[] {
    return Array.from(Dropdown(label).options, option => option.text);
}

/** The text box with the label. */
function Box(label: string): HTMLTextAreaElement {
    return screen.getByRole("textbox", { name: label });
}

/** The text box with the date format for file names. */
function FormatBox(): HTMLTextAreaElement {
    return Box("Date format for file names");
}

/** Replaces the date format in the text box by the typed one. */
async function TypeFormat(format: string): Promise<void> {
    await userEvent.clear(FormatBox());
    await userEvent.type(FormatBox(), format);
}

/** The text of the warning beside the date format, or null while it has none. */
function Warning(): string | null {
    return screen.queryByRole("button")?.getAttribute("aria-label") ?? null;
}

/** The live text about a date format that is not good. */
function LiveText(): Element | null {
    return document.querySelector(".format-in-use");
}

/** What the live text says, which is nothing while the date format in the text box is good. */
function InUse(): string | null | undefined {
    return LiveText()?.textContent;
}

AddLayout();
AddPopovers();
afterEach(cleanup);

await test("the section stands behind the game files on Setup", async () => {
    await StartApp();
    const titles = Array.from(document.querySelectorAll(".setup h2"), title => title.textContent);
    Assert.deepEqual(titles, ["Game files", "Date and time"]);
});

await test("at first dates have slashes, and the order and the clock follow each change of the language", () => {
    const settings = DrawSection();
    const shown = ["en", "de", "ja", "ko"].map(code => {
        ChangeLanguage(settings, code);
        return [...Chosen(), Box("Example").value];
    });
    Assert.deepEqual(shown, [
        ["Same as language", "Slash (/)", "Same as language", "12/31/2026 5:08 PM"],
        ["Same as language", "Slash (/)", "Same as language", "31/12/2026 17:08"],
        ["Same as language", "Slash (/)", "Same as language", "2026/12/31 17:08"],
        ["Same as language", "Slash (/)", "Same as language", "2026/12/31 5:08 PM"],
    ]);
});

await test("the language is the first choice for the order and the clock, and no choice for the separator", () => {
    DrawSection();
    Assert.deepEqual(ChoicesOf("Order of day, month and year"),
        ["Same as language", "Month, day, year", "Day, month, year", "Year, month, day"]);
    Assert.deepEqual(ChoicesOf("Clock"), ["Same as language", "12 hours", "24 hours"]);
    Assert.deepEqual(ChoicesOf("Separator in dates"), ["Slash (/)", "Hyphen (-)"]);
});

await test("a chosen order stays in another language, whose clock the times still follow", async () => {
    const settings = DrawSection();
    await userEvent.selectOptions(Dropdown("Order of day, month and year"), "Year, month, day");
    Assert.equal(Box("Example").value, "2026/12/31 5:08 PM");
    ChangeLanguage(settings, "de");
    Assert.equal(Box("Example").value, "2026/12/31 17:08");
});

await test("a chosen clock stays in another language, whose order the dates still follow", async () => {
    const settings = DrawSection();
    await userEvent.selectOptions(Dropdown("Clock"), "24 hours");
    Assert.equal(Box("Example").value, "12/31/2026 17:08");
    ChangeLanguage(settings, "de");
    ChangeLanguage(settings, "ko");
    Assert.equal(Box("Example").value, "2026/12/31 17:08");
});

await test("the clock and the order each follow the language again, and leave the other as it is", async () => {
    const settings = DrawSection({ DateOrder: "YearMonthDay", Clock: "TwentyFourHours" });
    Assert.deepEqual(Chosen(), ["Year, month, day", "Slash (/)", "24 hours"]);
    await userEvent.selectOptions(Dropdown("Clock"), "Same as language");
    Assert.deepEqual(Chosen(), ["Year, month, day", "Slash (/)", "Same as language"]);
    Assert.equal(Box("Example").value, "2026/12/31 5:08 PM");
    ChangeLanguage(settings, "de");
    Assert.equal(Box("Example").value, "2026/12/31 17:08");
    await userEvent.selectOptions(Dropdown("Order of day, month and year"), "Same as language");
    Assert.deepEqual(Chosen(), ["Same as language", "Slash (/)", "Same as language"]);
    Assert.equal(Box("Example").value, "31/12/2026 17:08");
    ChangeLanguage(settings, "en");
    Assert.equal(Box("Example").value, "12/31/2026 5:08 PM");
});

await test("the user can put hyphens into dates and slashes back", async () => {
    DrawSection();
    await userEvent.selectOptions(Dropdown("Separator in dates"), "Hyphen (-)");
    Assert.equal(Box("Example").value, "12-31-2026 5:08 PM");
    await userEvent.selectOptions(Dropdown("Separator in dates"), "Slash (/)");
    Assert.equal(Box("Example").value, "12/31/2026 5:08 PM");
});

await test("the user can only read the examples, and their labels and descriptions belong to them", () => {
    DrawSection();
    const boxes = [Box("Example"), Box("Example of a file name")];
    Assert.deepEqual(boxes.map(box => box.readOnly), [true, true]);
    Assert.deepEqual(boxes.map(box => document.getElementById(box.getAttribute("aria-describedby") ?? "")?.textContent),
        [EnglishTexts.DateExampleDescription, EnglishTexts.FileNameExampleDescription]);
});

await test("the example of a name follows each key, and a format counts on Enter and on leaving the box", async () => {
    const settings = DrawSection();
    const name = Box("Example of a file name");
    Assert.deepEqual([FormatBox().value, name.value], ["yyyy-MM-dd-HH-mm-ss", "2026-12-31-17-08-09.csv"]);
    await TypeFormat("yyyy.M");
    Assert.equal(name.value, "2026.12.csv");
    Assert.equal(settings.State.getState().FileDateFormat, "yyyy-MM-dd-HH-mm-ss");
    await userEvent.keyboard("{Enter}");
    Assert.equal(settings.State.getState().FileDateFormat, "yyyy.M");
    await userEvent.type(FormatBox(), " h tt");
    Assert.equal(name.value, "2026.12 5 PM.csv");
    await userEvent.tab();
    Assert.equal(settings.State.getState().FileDateFormat, "yyyy.M h tt");
    Assert.deepEqual([Warning(), InUse()], [null, ""]);
});

await test("a format that counted does not come back when another tab saves the one from before", async () => {
    const settings = DrawSection();
    await TypeFormat("yyyy.M");
    await userEvent.keyboard("{Enter}");
    Assert.equal(settings.State.getState().FileDateFormat, "yyyy.M");
    act(() => {
        settings.ChooseDates({ FileDateFormat: "yyyy-MM-dd-HH-mm-ss" });
    });
    Assert.equal(FormatBox().value, "yyyy-MM-dd-HH-mm-ss");
    await userEvent.tab();
    cleanup();
    Assert.equal(settings.State.getState().FileDateFormat, "yyyy-MM-dd-HH-mm-ss");
});

await test("a format that is not good has a warning, and the last good one stays in use and shows", async () => {
    const settings = DrawSection({ FileDateFormat: "yyyy-MM-dd" });
    const refused = [["MM/dd", /character \/ .* hyphen/], ["CON", /Windows keeps .* in front/],
        ["x".repeat(201), /too long .* Shorten/]] as const;

    for (const [format, message] of refused) {
        await TypeFormat(format);
        await userEvent.keyboard("{Enter}");
        Assert.match(Warning() ?? "", message);
        Assert.equal(FormatBox().value, format);
        Assert.equal(FormatBox().getAttribute("aria-invalid"), "true");
        Assert.equal(InUse(), `${Warning() ?? ""} The app still uses the last good format: yyyy-MM-dd`);
        Assert.equal(Box("Example of a file name").value, "2026-12-31.csv");
        Assert.equal(settings.State.getState().FileDateFormat, "yyyy-MM-dd");
    }

    await TypeFormat("MM-dd");
    Assert.deepEqual([Warning(), InUse()], [null, ""]);
});

await test("an emptied box has a warning that names a format, and the last good one stays in use", async () => {
    const settings = DrawSection();
    await userEvent.clear(FormatBox());
    await userEvent.tab();
    Assert.equal(Warning(), "The date format is empty. Type one, such as yyyy-MM-dd-HH-mm-ss.");
    Assert.equal(InUse(), "The date format is empty. Type one, such as yyyy-MM-dd-HH-mm-ss. "
    + "The app still uses the last good format: yyyy-MM-dd-HH-mm-ss");
    Assert.equal(settings.State.getState().FileDateFormat, "yyyy-MM-dd-HH-mm-ss");
});

await test("a screen reader hears why a format is not good at the key that makes it so", async () => {
    DrawSection();
    const live = LiveText();
    Assert.deepEqual([live?.getAttribute("aria-live"), live?.textContent], ["polite", ""]);
    await userEvent.type(FormatBox(), ":");
    Assert.equal(LiveText(), live);
    Assert.equal(live?.textContent, "Not every system allows the character : in a file name. Use another one, such as "
    + "a hyphen. The app still uses the last good format: yyyy-MM-dd-HH-mm-ss");
});

await test("the page explains each group of letters, names those with a leading zero and shows what each gives", () => {
    DrawSection();
    const rows = Array.from(document.querySelectorAll(".date-letters > div"),
        row => Array.from(row.children, part => part.textContent).join(": "));
    Assert.deepEqual(rows, ["yyyy, yy: Year: 2026, 26", "MM, M: Month, MM with a leading zero: 12, 12",
        "dd, d: Day, dd with a leading zero: 31, 31", "HH, H: Hour from 0 to 23, HH with a leading zero: 17, 17",
        "hh, h: Hour from 1 to 12, hh with a leading zero: 05, 5", "tt: AM or PM: PM",
        "mm, m: Minute, mm with a leading zero: 08, 8", "ss, s: Second, ss with a leading zero: 09, 9"]);
});