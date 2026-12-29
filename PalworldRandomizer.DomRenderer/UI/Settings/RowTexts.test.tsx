import Assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { cleanup, render, screen } from "@testing-library/react";
import EnglishTexts from "../../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import { DescriptionButtonWords } from "./DescriptionButtonWords.ts";
import { SettingRow } from "./SettingRow.tsx";

/** Draws a row with the description, and returns each block of it: the name of its element and its texts. */
function BlocksOf(description: string): readonly (readonly (string | null)[])[] {
    render(<SettingRow Label="Mode" Description={description} ButtonWords={DescriptionButtonWords(EnglishTexts)}>
        {attributes => <input type="text" {...attributes} />}
    </SettingRow>);
    const id = screen.getByRole("textbox", { name: "Mode" }).getAttribute("aria-describedby") ?? "";
    return Array.from(document.getElementById(id)?.children ?? [], block => [block.localName,
        ...block.localName === "ul" ? Array.from(block.children, item => item.textContent) : [block.textContent]]);
}

afterEach(cleanup);

await test("a description of one paragraph shows as it is, also with a hyphen in it", () => {
    Assert.deepEqual(BlocksOf("Scales the level - never above 80."), [["p", "Scales the level - never above 80."]]);
});

await test("an empty line parts two paragraphs", () => {
    Assert.deepEqual(BlocksOf("Why the fix exists.\n\nThe fix: What it does."),
        [["p", "Why the fix exists."], ["p", "The fix: What it does."]]);
});

await test("lines that begin with a hyphen are the items of a list, which shows no hyphens", () => {
    Assert.deepEqual(BlocksOf("How levels scale.\n\n- Full: Both levels.\n- Extend Min./Max.: One of them."),
        [["p", "How levels scale."], ["ul", "Full: Both levels.", "Extend Min./Max.: One of them."]]);
});