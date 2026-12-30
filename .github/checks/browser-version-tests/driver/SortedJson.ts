/** The value as JSON whose objects have their keys in the order of the alphabet. Runs in the page too. */
export function SortedJson(value: unknown): string {
    /** The part with its keys in order, at any depth. */
    function Sorted(part: unknown): unknown {
        if (Array.isArray(part)) {
            return part.map(Sorted);
        }

        return typeof part === "object" && part !== null
            ? Object.fromEntries(Object.entries(part).sort(([one], [other]) => one < other ? -1 : 1)
                .map(([key, inner]) => [key, Sorted(inner)]))
            : part;
    }

    return JSON.stringify(Sorted(value));
}