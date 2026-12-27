import Assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { test } from "node:test";

/** What the app marks with a shadow or a background: the style sheet and the selector of the marked element. */
const _marks = [
    ["GameFiles.css", ".file-box[data-needed=\"true\"]"],
    ["GameFiles.css", ".file-box[data-dragged-over=\"true\"]"],
    ["../Tabs/TabStrip.css", ".strip-button[data-next=\"true\"]"],
] as const;

/** The line that a contrast theme draws around the marked element, in the color that marks what is chosen. */
const _line = /^\s*(?:outline|border): \S+ (?:solid|dashed) Highlight;/;

await test("the style sheets give each mark of the game files a line in a contrast theme", async () => {
    await Promise.all(_marks.map(async ([sheet, selector]) => {
        const text = await readFile(new URL(sheet, import.meta.url), "utf8");
        const [, contrast] = text.split("@media (forced-colors: active) {");
        Assert.match(contrast?.split(`${selector} {`)[1] ?? "", _line, selector);
    }));
});