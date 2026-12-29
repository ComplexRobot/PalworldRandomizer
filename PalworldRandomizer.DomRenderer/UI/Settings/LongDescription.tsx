import { type ReactNode, useRef, useState } from "react";
import { flushSync } from "react-dom";
import { EndsTextDrag } from "../Shared/EndsTextDrag.ts";
import { type IPoint, PointOf } from "../Shared/IPoint.ts";
import { ScrollWindowTo } from "../Shared/ScrollWindowTo.ts";
import { DropSecondClick } from "../Shared/SecondClick.ts";
import { DescriptionText } from "./DescriptionText.tsx";
import type { IRowTexts } from "./IRowTexts.ts";
import { OpenSymbol } from "./OpenSymbol.tsx";

/** What a long description shows. */
interface ILongDescriptionProperties extends IRowTexts {
    /** The start of the description, which shows at first with an ellipsis. */
    readonly Start: string;

    /** The id of the whole description, by which each control of the row names it. */
    readonly DescriptionId: string;
}

/**
 * The start of a long description with a button. A click on the button or on the text shows the whole description in
 * its place, and the next click cuts it again. The button is one element all the time, so that it keeps the focus. It
 * is invisible and lies around the text while the whole description shows. Its clicks reach the element around both,
 * which alone takes them. A hidden element holds the whole description for a screen reader. The window follows the
 * start when the user cuts a description that began above it.
 */
export function LongDescription(properties: ILongDescriptionProperties): ReactNode {
    const { Description: description, ButtonWords: words } = properties;
    const [isOpen, setIsOpen] = useState(false);
    const press = useRef<IPoint>({ Left: 0, Top: 0 });
    return <>
        <div className="setting-description long-description" role="presentation" onMouseDown={event => {
            press.current = PointOf(event);
        }} onClick={event => {
            if (EndsTextDrag(press.current, event.nativeEvent)) {
                return;
            }

            DropSecondClick(event.nativeEvent);
            flushSync(() => {
                setIsOpen(!isOpen);
            });

            if (isOpen) {
                ScrollWindowTo(event.currentTarget);
            }
        }}>
            {isOpen ? <DescriptionText Description={description} /> : properties.Start}
            <span className="description-end">
                {!isOpen && "…"}
                <button type="button" className="description-button" aria-expanded={isOpen}
                    aria-label={`${isOpen ? words.Less : words.More} ${properties.Label}`}>
                    {!isOpen && <OpenSymbol />}
                </button>
            </span>
        </div>
        <div id={properties.DescriptionId} hidden>{description}</div>
    </>;
}