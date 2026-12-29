import Assert from "node:assert/strict";
import { test } from "node:test";
import { DescriptionStart } from "./DescriptionStart.ts";

/** A text of the length, in words of nine letters with a space after each. */
function WordsOf(length: number): string {
    return "character ".repeat(length).slice(0, length);
}

await test("a description of 200 characters shows whole, and one of 201 is cut", () => {
    Assert.equal(DescriptionStart(WordsOf(200)), null);
    Assert.equal(DescriptionStart(WordsOf(201)), `${WordsOf(149)}…`);
});

await test("the start ends at the last whole word within 150 characters", () => {
    const rest = ` ${WordsOf(200)}`;
    Assert.equal(DescriptionStart(`${WordsOf(149)}s${rest}`), `${WordsOf(149)}s…`);
    Assert.equal(DescriptionStart(`${WordsOf(149)}ss${rest}`), `${WordsOf(139)}…`);
});

await test("the ellipsis takes the place of a period or a comma behind the last word", () => {
    [".", ","].forEach(mark => {
        Assert.equal(DescriptionStart(`${WordsOf(149)}${mark} ${WordsOf(200)}`), `${WordsOf(149)}…`);
    });
});

await test("a short first paragraph shows all its words, and nothing of what follows it", () => {
    ["\n\n", "\n\n- "].forEach(gap => {
        Assert.equal(DescriptionStart(`How levels scale, roughly.${gap}${WordsOf(200)}`), "How levels scale, roughly…");
    });
    Assert.equal(DescriptionStart(`${WordsOf(149)}.\n\n${WordsOf(200)}`), `${WordsOf(149)}…`);
});