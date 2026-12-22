import type { ReactNode } from "react";

/** The character of each symbol in the font Fluent System Icons, by the name of the symbol in the font. */
const _characters = {
    Add: "\uF109",
    ArrowMove: "\uF8E5",
    ArrowUndo: "\uF199",
    Dismiss: "\uF369",
    Grid: "\uF462",
    Maximize: "\uE7EB",
    Subtract: "\uEBD0",
} as const;

/** The name of a symbol. */
export type SymbolName = keyof typeof _characters;

/** What a symbol shows. */
interface ISymbolProperties {
    /** The name of the symbol. */
    readonly Name: SymbolName;
}

/** A symbol, which only decorates and which assistive technology skips. */
export function SymbolText(properties: ISymbolProperties): ReactNode {
    return <span className="symbol" aria-hidden="true">{_characters[properties.Name]}</span>;
}