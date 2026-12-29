import { DescriptionBlocks } from "./DescriptionBlocks.ts";

/** The most characters of a description that a row shows whole at once. */
const _longestWhole = 200;

/** The most characters of the start of a longer one, unless its first sentence alone has more. */
const _longestStart = 150;

/** The period at the end of a start, in whose place the row shows an ellipsis. */
const _lastPeriod = /\.$/;

/**
 * The start of a description that is too long to show whole at once, without its last period, or null for a shorter
 * one. It holds as many whole sentences of the first paragraph as fit, and at least the first one.
 */
export function DescriptionStart(description: string): string | null {
    if (description.length <= _longestWhole) {
        return null;
    }

    const paragraph = DescriptionBlocks(description)[0]?.Texts[0] ?? "";
    const sentences = new Intl.Segmenter(undefined, { granularity: "sentence" }).segment(paragraph);
    const ends = Array.from(sentences, ({ index, segment }) => index + segment.trimEnd().length);
    return paragraph.slice(0, ends.findLast(end => end <= _longestStart) ?? ends[0]).replace(_lastPeriod, "");
}