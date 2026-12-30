import { AnswersOfOtherTests } from "./AnswersOfOtherTests.ts";
import { CoveredAnswers } from "./CoveredAnswers.ts";
import type { MadeUpSystem } from "./MadeUpSystem.ts";

/** The answers for which no question asks the real host of the system, and which no other test brings about there. */
export function UncoveredAnswers(system: MadeUpSystem, answers: readonly string[]): readonly string[] {
    return answers.filter(answer => ![CoveredAnswers, AnswersOfOtherTests].some(list =>
        list[answer]?.includes(system) === true));
}