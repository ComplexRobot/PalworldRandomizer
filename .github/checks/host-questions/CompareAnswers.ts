import { IsObject } from "../made-up-host/IsObject.ts";
import type { IAnswerPair } from "./IAnswerPair.ts";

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

/**
 * What is wrong with the answers, or null when both hosts gave the same one and that of the real host came in time. A
 * question without an answer is wrong, also when neither host gave one.
 */
export function ProblemOf({ Real: real, MadeUp: madeUp }: IAnswerPair): string | null {
    const failures = [["real", real], ["made-up", madeUp]] as const;
    const missing = failures.filter(([, { Failure: failure }]) => failure !== null)
        .map(([host, { Failure: failure }]) => `The ${host} host gave no answer: ${String(failure)}`);

    if (missing.length > 0) {
        return missing.join("\n");
    }

    const differences = Differences(real.Answer, madeUp.Answer, "");

    if (differences.length > 0) {
        return ["The hosts answered differently.", ...differences].join("\n");
    }

    return real.Milliseconds > real.Limit
        ? `The answer of the real host came after ${String(real.Milliseconds)} ms, and it has ${String(real.Limit)}.`
        : null;
}