import Assert from "node:assert/strict";
import { test } from "node:test";
import { DescriptionStart } from "./DescriptionStart.ts";

/** A sentence of the length with its period, in words of nine letters with a space after each. */
function SentenceOf(length: number): string {
    return `C${"haracter c".repeat(length).slice(0, length - 2)}.`;
}

/** The sentence without its period, as a start ends with it. */
function EndOf(sentence: string): string {
    return sentence.slice(0, -1);
}

await test("a description of 200 characters shows whole, and one of 201 is cut", () => {
    const first = SentenceOf(99);
    Assert.equal(DescriptionStart(`${first} ${SentenceOf(100)}`), null);
    Assert.equal(DescriptionStart(`${first} ${SentenceOf(101)}`), EndOf(first));
});

await test("the start holds the whole sentences within 150 characters", () => {
    const [first, last] = [SentenceOf(49), SentenceOf(200)];
    const fitting = `${first} ${SentenceOf(100)}`;
    Assert.equal(DescriptionStart(`${fitting} ${last}`), EndOf(fitting));
    Assert.equal(DescriptionStart(`${first} ${SentenceOf(101)} ${last}`), EndOf(first));
});

await test("a longer first sentence shows whole", () => {
    const first = SentenceOf(151);
    Assert.equal(DescriptionStart(`${first} ${SentenceOf(60)}`), EndOf(first));
});

await test("an abbreviation inside a sentence does not end it", () => {
    ["Lamball, Cattiva, etc. will spawn there", "Some humans spawn alone (e.g., Zoe and Marcus)"].forEach(first => {
        Assert.equal(DescriptionStart(`${first}. ${SentenceOf(200)}`), first);
    });
});

await test("a short first paragraph shows all its sentences, and nothing of what follows it", () => {
    ["\n\n", "\n\n- "].forEach(gap => {
        Assert.equal(DescriptionStart(`Levels scale. Roughly.${gap}${SentenceOf(200)}`), "Levels scale. Roughly");
    });
});