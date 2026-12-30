/**
 * What is wrong with the error log after the end of a start, or null. Each entry has to hold all texts of an expected
 * one of its own. A start that broke off need not have written each expected one.
 */
export function LogProblem(expected: readonly (readonly string[])[], entries: readonly string[],
    isWhole: boolean): string | null {
    const missing = [...expected];
    const problems: string[] = [];

    for (const entry of entries) {
        const place = missing.findIndex(texts => texts.every(text => entry.includes(text)));

        if (place === -1) {
            problems.push(`The app logged an error that nothing explains:\n${entry}`);
        } else {
            missing.splice(place, 1);
        }
    }

    if (isWhole) {
        problems.push(...missing.map(texts => `The app did not log an entry with ${JSON.stringify(texts)}.`));
    }

    return problems.length === 0 ? null : problems.join("\n");
}