import { DescriptionBlocks } from "./DescriptionBlocks.ts";

/** The most characters of a description that a row shows whole at once. */
const _longestWhole = 200;

/** The most characters of the start of a longer one. */
const _longestStart = 150;

/** What the ellipsis replaces at the end of a start. */
const _endMarks = /[.,]+$/;

/**
 * The start of a description that is too long to show whole at once, with an ellipsis, or null for a shorter one. It
 * holds whole words of the first paragraph.
 */
export function DescriptionStart(description: string): string | null {
    if (description.length <= _longestWhole) {
        return null;
    }

    const paragraph = DescriptionBlocks(description)[0]?.Texts[0] ?? "";
    const start = paragraph.length <= _longestStart ? paragraph
        : paragraph.slice(0, paragraph.lastIndexOf(" ", _longestStart));
    return `${start.replace(_endMarks, "")}…`;
}