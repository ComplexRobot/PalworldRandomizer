/** A block of a description: a paragraph or a list. */
interface IDescriptionBlock {
    /** Whether the block is a list. */
    readonly IsList: boolean;

    /** The items of the list, or the one text of the paragraph. */
    readonly Texts: readonly string[];
}

/** What stands between two blocks. */
const _blockEnd = "\n\n";

/** What each line of a list begins with. */
const _itemStart = "- ";

/** The block with the text, which is a list when each of its lines is an item. */
function BlockOf(text: string): IDescriptionBlock {
    const lines = text.split("\n");
    return lines.every(line => line.startsWith(_itemStart))
        ? { IsList: true, Texts: lines.map(line => line.slice(_itemStart.length)) }
        : { IsList: false, Texts: [text] };
}

/** The blocks of a description, which empty lines keep apart. */
export function DescriptionBlocks(description: string): readonly IDescriptionBlock[] {
    return description.split(_blockEnd).map(BlockOf);
}