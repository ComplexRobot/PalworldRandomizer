/**
 * Why each test failed, by its name, or null when it passed. Results of one name count as one, which fails when any of
 * them does.
 */
export function MergeResults(
    results: readonly (readonly [string, string | null])[]): ReadonlyMap<string, string | null> {
    const failures = new Map<string, string | null>();
    results.forEach(([name, failure]) => failures.set(name, failures.get(name) ?? failure));
    return failures;
}