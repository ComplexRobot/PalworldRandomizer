import Assert from "node:assert/strict";
import { test } from "node:test";
import { ProblemOf } from "./CompareAnswers.ts";
import type { IAnswer } from "./IAnswer.ts";

/** An answer that came after the milliseconds, or a failure. */
function Answer(answer: unknown, milliseconds = 1, failure: string | null = null): IAnswer {
    return { Name: "GameFiles: a folder", Answer: answer, Failure: failure, Milliseconds: milliseconds, Limit: 100 };
}

await test("the same answer in time is right", () => {
    Assert.equal(ProblemOf({ Real: Answer(["Folder"]), MadeUp: Answer(["Folder"]) }), null);
});

await test("a different answer names both", () => {
    const problem = ProblemOf({ Real: Answer("Missing"), MadeUp: Answer("Folder") }) ?? "";
    Assert.match(problem, /Real host: +"Missing"\nMade-up host: "Folder"/);
});

await test("a different part names its place alone, and the order of the fields does not matter", () => {
    const problem = ProblemOf({
        Real: Answer({ Kind: "Ready", Levels: [1, 2] }), MadeUp: Answer({ Levels: [1, 3], Kind: "Ready" }),
    });
    Assert.equal(problem, "The hosts answered differently.\nAt /Levels/1:\nReal host:    2\nMade-up host: 3");
});

await test("a right answer that came late names its time", () => {
    Assert.match(ProblemOf({ Real: Answer(null, 101), MadeUp: Answer(null) }) ?? "", /after 101 ms, and it has 100/);
});

await test("a question that breaks on both hosts alike is wrong", () => {
    const broken = Answer(null, 1, "the question broke");
    Assert.equal(ProblemOf({ Real: broken, MadeUp: broken }),
        "The real host gave no answer: the question broke\nThe made-up host gave no answer: the question broke");
});