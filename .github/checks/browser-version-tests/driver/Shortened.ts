/** The most characters of one text in a failure. GitHub's machine stands still at a line with millions of them. */
const _longest = 4000;

/** The text, or its start and its end when it is long. */
export function Shortened(text: string): string {
    return text.length <= _longest ? text
        : `${text.slice(0, _longest / 2)} [... ${String(text.length)} characters ...] ${text.slice(-_longest / 2)}`;
}