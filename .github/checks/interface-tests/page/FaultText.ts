/** The most faults that a failure names. */
const _shownFaults = 6;

/** The first of the faults as the text of a failure, each in a line of its own. */
export function FaultText(faults: readonly string[]): string {
    return faults.slice(0, _shownFaults).join("\n");
}