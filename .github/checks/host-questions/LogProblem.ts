import type { ILogEntries } from "./ILogEntries.ts";

/** Takes the first of the texts away that the entry holds all of. Tells whether there was one. */
function Take(texts: (readonly string[])[], entry: string): boolean {
    const place = texts.findIndex(parts => parts.every(part => entry.includes(part)));

    if (place !== -1) {
        texts.splice(place, 1);
    }

    return place !== -1;
}

/**
 * What is wrong with the error log after the end of a start, or null. Each entry has to hold all texts of an expected
 * or a possible one of its own. A start that broke off need not have written each expected one.
 */
export function LogProblem(known: ILogEntries, entries: readonly string[], isWhole: boolean): string | null {
    const missing = [...known.Expected];
    const possible = [...known.Possible];
    const unexplained = entries.filter(entry => !Take(missing, entry) && !Take(possible, entry));
    const problems = [
        ...unexplained.map(entry => `The app logged an error that nothing explains:\n${entry}`),
        ...isWhole ? missing.map(texts => `The app did not log an entry with ${JSON.stringify(texts)}.`) : [],
    ];
    return problems.length === 0 ? null : problems.join("\n");
}