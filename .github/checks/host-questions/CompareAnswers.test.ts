import Assert from "node:assert/strict";
import { test } from "node:test";
import { CompareAnswers } from "./CompareAnswers.ts";
import type { IAnswer } from "./IAnswer.ts";

/** The question of the tests. */
const _name = "GameFiles: a folder";

/** An answer that came after the milliseconds. */
function Answer(answer: unknown, milliseconds = 1): IAnswer {
    return { Name: _name, Answer: answer, Milliseconds: milliseconds, Limit: 100 };
}

/** What the comparison says about the question. */
function Problem(real: readonly IAnswer[], madeUp: readonly IAnswer[]): string | null | undefined {
    return CompareAnswers({ Real: { Answers: real, Kinds: [] }, MadeUp: { Answers: madeUp, Kinds: [] } }).get(_name);
}

await test("the same answer in time is right", () => {
    Assert.equal(Problem([Answer(["Folder"])], [Answer(["Folder"])]), null);
});

await test("a different answer names both", () => {
    const problem = Problem([Answer("Missing")], [Answer("Folder")]) ?? "";
    Assert.match(problem, /Real host: +"Missing"\nMade-up host: "Folder"/);
});

await test("a different part names its place alone, and the order of the fields does not matter", () => {
    const problem = Problem([Answer({ Kind: "Ready", Levels: [1, 2] })], [Answer({ Levels: [1, 3], Kind: "Ready" })]);
    Assert.equal(problem, "The hosts answered differently.\nAt /Levels/1:\nReal host:    2\nMade-up host: 3");
});

await test("a right answer that came late names its time", () => {
    Assert.match(Problem([Answer(null, 101)], [Answer(null)]) ?? "", /after 101 ms, and it has 100/);
});

await test("a question that only one host got is wrong", () => {
    Assert.match(Problem([], [Answer(null)]) ?? "", /Real host: +"it did not get the question"/);
    Assert.match(Problem([Answer(null)], []) ?? "", /Made-up host: "it did not get the question"/);
});