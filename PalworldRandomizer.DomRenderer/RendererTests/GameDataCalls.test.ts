import Assert from "node:assert/strict";
import { afterEach, beforeEach, mock, test } from "node:test";
import { setImmediate as NextTurn } from "node:timers/promises";
import { GameDataCalls } from "../Browser/GameDataCalls.ts";
import { MostUnanswered, QuestionMilliseconds } from "../Browser/WatchAnswers.ts";

/** The calls into a .NET whose loading and answers the test settles, and what the page asked and heard. */
interface IPlannedCalls {
    /** The loading. */
    readonly Loading: PromiseWithResolvers<undefined>;

    /** The text of each end of .NET that the page heard of. */
    readonly Ends: readonly string[];

    /** The questions of the page, in their order. */
    readonly Questions: readonly PromiseWithResolvers<undefined>[];

    /** How each loading ended. */
    readonly Results: readonly string[];

    /** Has .NET load two files, and keeps how that ends. */
    Load(): void;
}

/** Plans the calls into a .NET that has got none yet. */
function NewCalls(): IPlannedCalls {
    const loading = Promise.withResolvers<undefined>();
    const ends: string[] = [];
    const results: string[] = [];
    const questions: PromiseWithResolvers<undefined>[] = [];
    const calls = new GameDataCalls({
        Listen: () => Promise.resolve(),
        Load: () => loading.promise,

        /** Keeps the question. */
        Stop() {
            const question = Promise.withResolvers<undefined>();
            questions.push(question);
            return question.promise;
        },
    }, error => ends.push(error.message));
    return {
        Loading: loading, Ends: ends, Questions: questions, Results: results,

        /** Has .NET load two files, and keeps how that ends. */
        Load() {
            const files = { Archive: new File([], "Pal-Windows.pak"), Mappings: new File([], "Mappings.usmap") };
            calls.Load(1, "", files).then(() => results.push("Loaded"), (error: unknown) => {
                results.push(String(error));
            });
        },
    };
}

/** Lets the time of the count of questions pass. */
function Pass(questions: number): void {
    Array.from({ length: questions }).forEach(() => {
        mock.timers.tick(QuestionMilliseconds);
    });
}

beforeEach(() => {
    mock.timers.enable({ apis: ["setInterval"] });
});

afterEach(() => {
    mock.timers.reset();
});

await test("a .NET that answers no question of a minute has ended, which the page hears once", () => {
    const page = NewCalls();
    page.Load();
    Pass(MostUnanswered);
    Assert.deepEqual(page.Ends, []);
    Pass(MostUnanswered);
    Assert.deepEqual(page.Ends, [".NET does not answer any more."]);
    Assert.equal(page.Questions.length, MostUnanswered);
});

await test("one answer begins the count again, and a question that fails is no answer", async () => {
    const page = NewCalls();
    page.Load();
    Pass(MostUnanswered);
    page.Questions.at(-1)?.resolve(undefined);
    await NextTurn();
    Pass(MostUnanswered);
    Assert.deepEqual(page.Ends, []);
    page.Questions.at(-1)?.reject(new Error("planted"));
    await NextTurn();
    Pass(1);
    Assert.deepEqual(page.Ends, [".NET does not answer any more. Its last error: planted"]);
});

await test("an answer after a question that failed drops the error of that question", async () => {
    const page = NewCalls();
    page.Load();
    Pass(1);
    page.Questions.at(-1)?.reject(new Error("planted"));
    await NextTurn();
    Pass(1);
    page.Questions.at(-1)?.resolve(undefined);
    await NextTurn();
    Pass(MostUnanswered + 1);
    Assert.deepEqual(page.Ends, [".NET does not answer any more."]);
});

await test("the page asks nothing once the loading has ended or failed", async () => {
    const loaded = NewCalls();
    loaded.Load();
    loaded.Loading.resolve(undefined);
    const failed = NewCalls();
    failed.Load();
    failed.Loading.reject(new Error("planted"));
    await NextTurn();
    Assert.deepEqual([loaded.Results, failed.Results], [["Loaded"], ["Error: planted"]]);
    Pass(MostUnanswered + 1);
    Assert.deepEqual([loaded.Questions, failed.Questions, loaded.Ends, failed.Ends], [[], [], [], []]);
});