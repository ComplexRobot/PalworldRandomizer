import { type ReactNode, useState } from "react";
import { flushSync } from "react-dom";
import { ScrollWindowTo } from "../Shared/ScrollWindowTo.ts";
import { DropSecondClick } from "../Shared/SecondClick.ts";
import { DescriptionText } from "./DescriptionText.tsx";
import type { IRowLook } from "./IRowLook.ts";

/** What a long description shows. */
interface ILongDescriptionProperties extends Omit<IRowLook, "IsDisabled"> {
    /** The start of the description, which shows at first. */
    readonly Start: string;

    /** The id of the whole description, by which each control of the row names it. */
    readonly DescriptionId: string;
}

/**
 * The start of a long description with a link that shows the whole one in its place and cuts it again. The link is one
 * button all the time, so that it keeps the focus. A hidden element holds the whole description for a screen reader,
 * without the word of the link. The window follows the link when the end of a description goes away above it.
 */
export function LongDescription(properties: ILongDescriptionProperties): ReactNode {
    const { Description: description, LinkWords: words } = properties;
    const [isOpen, setIsOpen] = useState(false);
    const word = isOpen ? words.Less : words.More;
    return <>
        <div className="setting-description long-description">
            {isOpen ? <DescriptionText Description={description} /> : <p>{properties.Start}</p>}
            <button type="button" className="description-link" aria-expanded={isOpen}
                aria-label={`${word} ${properties.Label}`} onClick={event => {
                    DropSecondClick(event.nativeEvent);
                    flushSync(() => {
                        setIsOpen(!isOpen);
                    });

                    if (isOpen) {
                        ScrollWindowTo(event.currentTarget);
                    }
                }}>
                {word}
            </button>
        </div>
        <div id={properties.DescriptionId} hidden>{description}</div>
    </>;
}