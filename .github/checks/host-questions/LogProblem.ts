import { HoldsAll } from "./HoldsAll.ts";

/** Takes the first of the expected entries away whose texts the entry holds. Tells whether there was one. */
function Take(expected: (readonly string[])[], entry: string): boolean {
    const place = expected.findIndex(texts => HoldsAll(entry, texts));

    if (place !== -1) {
        expected.splice(place, 1);
    }

    return place !== -1;
}

/**
 * What is wrong with the error log after the end of a start, or null. Each entry has to hold all texts of an expected
 * one of its own. A start that broke off need not have written each expected one.
 */
export function LogProblem(expected: readonly (readonly string[])[], entries: readonly string[],
    isWhole: boolean): string | null {
    const missing = [...expected];
    const unexplained = entries.filter(entry => !Take(missing, entry));
    const problems = [
        ...unexplained.map(entry => `The app logged an error that nothing explains:\n${entry}`),
        ...isWhole ? missing.map(texts => `The app did not log an entry with ${JSON.stringify(texts)}.`) : [],
    ];
    return problems.length === 0 ? null : problems.join("\n");
}