import Assert from "node:assert/strict";
import { test } from "node:test";
import { MostTries } from "../test-report/MostTries.ts";
import { QuestionTries } from "./QuestionTries.ts";

/** The name of the start in the tests. */
const _start = "the start";

/** The tries of each question after the starts, whose answers come as pairs of a name and what is wrong. */
function TriesAfter(...starts: readonly (readonly (readonly [string, string | null])[])[]): QuestionTries {
    const tries = new QuestionTries(_start);
    starts.forEach(answers => {
        tries.Note(new Map(answers));
    });
    return tries;
}

/** The tries of the question. */
function Of(tries: QuestionTries, name: string): readonly (string | null)[] | undefined {
    return tries.Checks.find(check => check.Name === name)?.Tries;
}

await test("right answers need no second start", () => {
    Assert.equal(TriesAfter([[_start, null], ["one", null]]).NeedsStart, false);
});

await test("a second start counts for the open question alone", () => {
    const tries = TriesAfter([[_start, null], ["one", "wrong"], ["two", null]],
        [[_start, null], ["one", null], ["two", null]]);
    Assert.deepEqual(Of(tries, "one"), ["wrong", null]);
    Assert.deepEqual(Of(tries, "two"), [null]);
    Assert.equal(tries.NeedsStart, false);
});

await test("a question that was right and is wrong in a second start stays wrong", () => {
    const tries = TriesAfter([[_start, null], ["one", "wrong"], ["two", null]],
        [[_start, null], ["one", null], ["two", "late"]]);
    Assert.deepEqual(Of(tries, "two"), [null, "late"]);
    Assert.equal(tries.NeedsStart, true);
});

await test("a second start without an answer is a failed try", () => {
    const tries = TriesAfter([[_start, null], ["one", "wrong"]], [[_start, "crashed"]]);
    Assert.deepEqual(Of(tries, "one"), ["wrong", "This start brought no answer."]);
    Assert.deepEqual(Of(tries, _start), [null, "crashed"]);
});

await test("a late failure of a start is a failed try of that start alone", () => {
    const tries = TriesAfter([[_start, "a late error"], ["one", null]], [[_start, null], ["one", null]]);
    Assert.deepEqual(Of(tries, _start), ["a late error", null]);
    Assert.deepEqual(Of(tries, "one"), [null]);
    Assert.equal(tries.NeedsStart, false);
});

await test("a question that a broken start did not get to has its first try in the next one", () => {
    const tries = TriesAfter([[_start, "crashed"]], [[_start, null], ["one", null]]);
    Assert.deepEqual(Of(tries, "one"), [null]);
});

await test("the starts end with the most tries", () => {
    const answers = [[_start, "crashed"]] as const;
    Assert.equal(TriesAfter(...Array.from({ length: MostTries - 1 }, () => answers)).NeedsStart, true);
    Assert.equal(TriesAfter(...Array.from({ length: MostTries }, () => answers)).NeedsStart, false);
});