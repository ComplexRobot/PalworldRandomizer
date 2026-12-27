import type { ReactNode } from "react";

/**
 * The character of each symbol in the font Fluent System Icons, by the name of the symbol in the font. The font calls
 * the symbol of Restore square_multiple.
 */
const _characters = {
    Add: "\uF109",
    ArrowLeft: "\uF15B",
    ArrowMove: "\uF8E5",
    ArrowRight: "\uF181",
    ArrowShuffle: "\uEF36",
    ArrowUndo: "\uF199",
    Code: "\uF2EF",
    Checkmark: "\uF294",
    ChevronDown: "\uF2A3",
    Dismiss: "\uF369",
    Folder: "\uF418",
    Grid: "\uF462",
    Maximize: "\uE7EB",
    MoreHorizontal: "\uE824",
    Options: "\uF587",
    ReOrderDotsVertical: "\uE9F8",
    Restore: "\uEB96",
    Settings: "\uF6A9",
    Subtract: "\uEBD0",
    Warning: "\uF869",
} as const;

/** The name of a symbol. */
export type SymbolName = keyof typeof _characters;

/** What a symbol shows. */
interface ISymbolProperties {
    /** The name of the symbol. */
    readonly Name: SymbolName;

    /** Whether the symbol is a small one. */
    readonly IsSmall?: true;
}

/** A symbol, which only decorates and which assistive technology skips. */
export function SymbolText(properties: ISymbolProperties): ReactNode {
    const className = properties.IsSmall ? "symbol small-symbol" : "symbol";
    return <span className={className} aria-hidden="true">{_characters[properties.Name]}</span>;
}