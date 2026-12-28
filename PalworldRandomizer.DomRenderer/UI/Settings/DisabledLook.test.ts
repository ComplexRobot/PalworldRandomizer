import Assert from "node:assert/strict";
import { test } from "node:test";
import { SheetParts } from "../Shared/TestSheets.ts";

/** What turns gray while it is disabled: the style sheet and the selector of each rule for it. */
const _grayParts = [
    ["SettingRow.css", ".row-part[data-disabled=\"true\"] > .row-part-caption"],
    ["SettingRow.css", ".setting-row[data-disabled=\"true\"] :is(.setting-label, .setting-description)"],
    ["OptionRows.css", ".option-button:disabled"],
    ["OptionRows.css", ".option-button:checked:disabled"],
    ["../Shared/Switch.css", ".switch:disabled"],
    ["../Shared/Switch.css", ".switch:checked:disabled"],
    ["../Shared/Switch.css", ".switch:indeterminate:disabled"],
    ["../Shared/ControlBox.css", ".select-box:disabled"],
] as const;

/** The declarations of the first rule of the style sheet with the selector, which may stand in a list of them. */
function RuleOf(sheet: string, selector: string): string {
    return sheet.split(selector)[1]?.split("{")[1]?.split("}")[0] ?? "";
}

await test("what is disabled is gray, and has the gray of the system in a contrast theme", async () => {
    const [colors, contrastColors] = await SheetParts(new URL("../Theme.css", import.meta.url));
    Assert.match(colors, /--color-disabled: var\(--color-text-faint\);/);
    Assert.match(contrastColors, /--color-disabled: GrayText;/);
    await Promise.all(_grayParts.map(async ([file, selector]) => {
        const [usual] = await SheetParts(new URL(file, import.meta.url));
        Assert.match(RuleOf(usual, selector), /var\(--color-disabled\);/, selector);
    }));
});