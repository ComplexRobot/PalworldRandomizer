import { memo, type ReactNode } from "react";

/** What a name that can wrap shows. */
interface IBreakableNameProperties {
    /** The name. */
    readonly Name: string;
}

/**
 * The places at which an internal name wraps: after an underscore, except before a number that ends the name, and
 * before the capital letter of a new word, but not inside a run of capital letters and digits.
 */
const _breaks = /(?<=_)(?!\d+$)|(?<=\p{Ll})(?=\p{Lu})|(?<=\d)(?=\p{Lu}\p{Ll})/u;

/** Draws the name with its places to wrap. */
function DrawBreakableName({ Name: name }: IBreakableNameProperties): ReactNode {
    const parts: readonly ReactNode[] = name.split(_breaks);
    return parts.reduce((before, part) => <>{before}<wbr />{part}</>);
}

/** A name of the game, which wraps between the words in it before it wraps inside one. */
export const BreakableName: (properties: IBreakableNameProperties) => ReactNode = memo(DrawBreakableName);