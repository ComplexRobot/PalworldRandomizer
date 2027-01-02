import { ErrorText } from "../../../../PalworldRandomizer.DomRenderer/Renderer/ErrorText.ts";
import type { IAnswer } from "../IAnswer.ts";
import type { IAnswerPair } from "../IAnswerPair.ts";
import type { IAsked } from "./IAsked.ts";
import type { IQuestion } from "./IQuestion.ts";
import { Pause } from "./Waiting.ts";

/** Asks the host the question. Waits twice the time after which an answer is late, so that a late one still shows. */
async function AskOne(question: IQuestion, asked: IAsked): Promise<IAnswer> {
    const { Name: name, Limit: limit } = question;
    const start = performance.now();
    const outcome = await Promise.race([
        question.Ask(asked).then((answer: unknown) => ({ Answer: answer ?? null, Failure: null }),
            (error: unknown) => ({ Answer: null, Failure: `The question broke: ${ErrorText(error)}` })),
        Pause(2 * limit).then(() => ({ Answer: null, Failure: `None came within ${String(2 * limit)} ms.` })),
    ]);
    return { Name: name, Limit: limit, Milliseconds: Math.round(performance.now() - start), ...outcome };
}

/** Asks both hosts the question, one after the other. The made-up host does not get one with a right answer. */
export async function AskPair(question: IQuestion, real: IAsked, madeUp: IAsked): Promise<IAnswerPair> {
    const { Name: name, Limit: limit, Expected: expected } = question;
    return {
        Real: await AskOne(question, real),
        MadeUp: expected === undefined ? await AskOne(question, madeUp)
            : { Name: name, Limit: limit, Milliseconds: 0, Answer: expected, Failure: null },
    };
}