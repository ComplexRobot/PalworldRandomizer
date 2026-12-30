import type { HostReport } from "./HostReport.ts";
import type { IAnswer } from "./IAnswer.ts";
import { IsObject } from "./IsObject.ts";

/** The answer of a host that did not get the question. */
const _unasked = "it did not get the question";

/** The value as a failure shows it. */
function Shown(value: unknown): string {
    return value === undefined ? "nothing" : JSON.stringify(value);
}

/** Each place at which the answers differ, with what both hosts gave there. The order of fields does not matter. */
function Differences(real: unknown, madeUp: unknown, place: string): readonly string[] {
    if (IsObject(real) && IsObject(madeUp) && Array.isArray(real) === Array.isArray(madeUp)) {
        const fields = [...new Set([...Object.keys(real), ...Object.keys(madeUp)])];
        return fields.flatMap(field => Differences(real[field], madeUp[field], `${place}/${field}`));
    }

    return Object.is(real, madeUp) ? [] : [[
        `At ${place === "" ? "/" : place}:`, `Real host:    ${Shown(real)}`, `Made-up host: ${Shown(madeUp)}`,
    ].join("\n")];
}

/** What is wrong with the answer of the real host, or null when the made-up one gave the same and it came in time. */
function ProblemOf(real: IAnswer | undefined, madeUp: IAnswer | undefined): string | null {
    const [realAnswer, madeUpAnswer] = [real, madeUp].map(answer => answer === undefined ? _unasked : answer.Answer);
    const differences = Differences(realAnswer, madeUpAnswer, "");

    if (differences.length > 0) {
        return ["The hosts answered differently.", ...differences].join("\n");
    }

    return real !== undefined && real.Milliseconds > real.Limit
        ? `The answer of the real host came after ${String(real.Milliseconds)} ms, and it has ${String(real.Limit)}.`
        : null;
}

/** The answers by the names of their questions. */
function ByName(answers: readonly IAnswer[]): ReadonlyMap<string, IAnswer> {
    return new Map(answers.map(answer => [answer.Name, answer] as const));
}

/** What is wrong with the answer to each question, by the name of the question. Null stands for a right answer. */
export function CompareAnswers({ Real: real, MadeUp: madeUp }: HostReport): ReadonlyMap<string, string | null> {
    const [realAnswers, madeUpAnswers] = [ByName(real.Answers), ByName(madeUp.Answers)];
    const names = new Set([...realAnswers.keys(), ...madeUpAnswers.keys()]);
    return new Map([...names].map(name =>
        [name, ProblemOf(realAnswers.get(name), madeUpAnswers.get(name))] as const));
}