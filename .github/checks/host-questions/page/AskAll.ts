import type { IAnswer } from "../IAnswer.ts";
import type { IAsked } from "./IAsked.ts";
import type { IQuestion } from "./IQuestion.ts";
import { Pause } from "./Waiting.ts";

/** The answer of a host that gives none within twice the time after which one is late. */
const _noAnswer = "no answer";

/** Asks the host the question. An error of the question itself is an answer too, so that the comparison names it. */
async function AskOne(question: IQuestion, asked: IAsked): Promise<IAnswer> {
    const { Name: name, Limit: limit } = question;
    const start = performance.now();
    const answer = await Promise.race([
        question.Ask(asked).catch((error: unknown) => `the question broke: ${String(error)}`),
        Pause(2 * limit).then(() => _noAnswer),
    ]);
    const milliseconds = Math.round(performance.now() - start);
    return { Name: name, Answer: answer ?? null, Milliseconds: milliseconds, Limit: limit };
}

/** Asks the host the questions one after the other. */
export async function AskAll(questions: readonly IQuestion[], asked: IAsked): Promise<readonly IAnswer[]> {
    const answers: IAnswer[] = [];

    for (const question of questions) {
        answers.push(await AskOne(question, asked));
    }

    return answers;
}

/** Asks the made-up host the questions, and takes the right answer to each one that it does not get. */
export function AskMadeUpAll(questions: readonly IQuestion[], asked: IAsked): Promise<readonly IAnswer[]> {
    return AskAll(questions.map(question => question.Expected === undefined ? question
        : { ...question, Ask: () => Promise.resolve(question.Expected) }), asked);
}