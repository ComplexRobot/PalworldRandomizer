/** The names of the tests that failed, a line for each, or null when none did. The tests are given by their names. */
export function FailedTests(tests: ReadonlyMap<string, string | null>): string | null {
    const failed = [...tests].filter(([, failure]) => failure !== null).map(([name]) => name);
    return failed.length === 0 ? null : failed.join("\n");
}