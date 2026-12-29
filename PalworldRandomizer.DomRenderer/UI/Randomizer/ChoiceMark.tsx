import type { ReactNode } from "react";
import type { FilterChoice } from "./FilterChoice.ts";

/** What the mark shows. */
interface IChoiceMarkProperties {
    /** What the user chose, or null for nothing. */
    readonly Choice: FilterChoice | null;
}

/** The place and the size of the part of a symbol that shows. */
interface IFrameProperties {
    /** The upper edge. */
    readonly Top: number;

    /** The height. */
    readonly Height: number;
}

/** An eye that is closed all around, with a filled circle in its center. */
function Eye(): ReactNode {
    return <>
        <path d="M1.8 10C3.6 6.5 6.6 4.7 10 4.7S16.4 6.5 18.2 10C16.4 13.5 13.4 15.3 10 15.3S3.6 13.5 1.8 10Z" />
        <circle cx="10" cy="10" r="2.7" fill="currentColor" stroke="none" />
    </>;
}

/** The part of the eye within a frame that is turned by 45 degrees, as the line through the eye is. */
function EyePart({ Top: top, Height: height }: IFrameProperties): ReactNode {
    return <svg x="-5" y={top} width="30" height={height} viewBox={`-5 ${String(top)} 30 ${String(height)}`}>
        <g transform="rotate(-45 10 10)"><Eye /></g>
    </svg>;
}

/**
 * The eye with a line through it, which has a gap on its upper side. Two frames leave the gap out, because a mask needs
 * an id, which each further symbol in the page would repeat.
 */
function CrossedEye(): ReactNode {
    return <g transform="rotate(45 10 10)">
        <EyePart Top={-5} Height={13.07} />
        <EyePart Top={10} Height={15} />
        <path d="M0.67 10H19.33" />
    </g>;
}

/** The shape for each choice, and a ring for a value without one. */
function ChoiceShape({ Choice: choice }: IChoiceMarkProperties): ReactNode {
    if (choice === null) {
        return <circle cx="10" cy="10" r="4.4" />;
    }

    return choice === "Included" ? <Eye /> : <CrossedEye />;
}

/** The symbol for what the user chose for a value of a filter. Assistive technology skips it. */
export function ChoiceMark({ Choice: choice }: IChoiceMarkProperties): ReactNode {
    return <svg className="choice-mark" viewBox="0 0 20 20" aria-hidden="true" fill="none" stroke="currentColor"
        strokeWidth="1.15" strokeLinecap="round" strokeLinejoin="round">
        <ChoiceShape Choice={choice} />
    </svg>;
}