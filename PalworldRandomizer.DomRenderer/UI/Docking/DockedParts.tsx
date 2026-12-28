import { type HTMLAttributes, type ReactNode, useRef, useState } from "react";
import type { Texts } from "../Texts/Texts.ts";
import { useAreaSize } from "./AreaSize.tsx";
import type { Arrangement } from "./Arrangement.ts";
import { SetHidden } from "./ArrangementRules.ts";
import { PlaceBesideBorders } from "./BorderSpace.ts";
import type { ChangeHandler } from "./ChangeHandler.ts";
import { DockedBorders } from "./DockedBorders.tsx";
import { DockedPanel } from "./DockedPanel.tsx";
import { DropArea } from "./DropArea.tsx";
import type { IDockedPart } from "./IDockedPart.ts";
import { NameOfPart } from "./NameOfPart.ts";
import { usePanelMoves } from "./PanelMoves.tsx";
import { PartPlace } from "./PartPlaces.ts";
import { PlaceStyle } from "./PlaceStyle.ts";
import { FittedTo, IsTooSmall, WithOpenPanel } from "./SmallArea.ts";

/** What an area of docked parts shows and does. */
interface IDockedPartsProperties {
    /** The arrangement, which holds each of the parts. */
    readonly Arrangement: Arrangement;

    /** The parts in the order in which the keyboard and a screen reader reach them. */
    readonly Parts: readonly IDockedPart[];

    /** What the main part shows. Once it is another object, the main part comes back from under a panel. */
    readonly MainSubject: object;

    /** The texts of the UI. */
    readonly Texts: Texts;

    /** Makes the change to the arrangement. */
    readonly OnChange: ChangeHandler;
}

/**
 * The tabIndex of a main part that takes the focus, which the Tab key reaches in its order. So the keys can scroll it
 * in every browser, also while it holds no control that takes the focus. A screen reader tells its name there.
 */
const _tabStop = 0;

/** The attributes by which a main part with the name takes the focus, or none when it does not take it. */
function FocusAttributes(name: string, takesFocus = false): HTMLAttributes<HTMLElement> {
    return takesFocus ? { role: "group", "aria-label": name, tabIndex: _tabStop } : {};
}

/**
 * The panel that covers the main part of a small area, null while none does, and what changes it. The main part comes
 * back once the area is no longer small or the main part shows another object.
 */
function useCovering(isSmall: boolean, mainSubject: object): readonly [string | null, (panel: string | null) => void] {
    const [covering, setCovering] = useState<string | null>(null);
    const [subject, setSubject] = useState(mainSubject);

    if (!isSmall && covering !== null) {
        setCovering(null);
    }

    if (subject !== mainSubject) {
        setSubject(mainSubject);
        setCovering(null);
    }

    return [covering, setCovering];
}

/**
 * Parts that fill the element around them as their arrangement says. All parts lie side by side in the document, in an
 * order that no change of the arrangement touches, because a part whose element moves in the document loses its scroll
 * position. While the area is too small for all parts, it shows the panels as strips and leaves the arrangement as it
 * is. A panel that the user opens then covers the main part until the user hides or drags it, the area grows or the
 * main part shows something else. Between open neighbors lie borders that change their sizes, and no part shows smaller
 * than its least size. During the drag of a panel, a highlighted area shows the place that the panel gets.
 */
export function DockedParts(properties: IDockedPartsProperties): ReactNode {
    const { Arrangement: arrangement, Parts: parts, MainSubject: mainSubject, Texts: texts } = properties;
    const { OnChange: onChange } = properties;
    const area = useRef<HTMLDivElement>(null);
    const size = useAreaSize(area);
    const isSmall = IsTooSmall(size, arrangement);
    const [covering, setCovering] = useCovering(isSmall, mainSubject);
    const panels = parts.filter(part => part.Title !== null).map(part => part.Name);
    const uncovered = FittedTo(size, arrangement, panels);
    const shown = covering === null ? uncovered : WithOpenPanel(size, arrangement, panels, covering);
    const main = parts.find(part => part.Title === null)?.Name;
    const { DropPlace: dropPlace, RowsFor: rowsFor, Press: press } = usePanelMoves({
        Arrangement: arrangement, Parts: parts, Panels: panels, Size: size, Texts: texts, OnChange: onChange,
        OnCover: setCovering,
    });

    /** Hides the panel or opens it again, in a small area only for as long as the area is small. */
    function SetPanelHidden(panel: string, isHidden: boolean): void {
        if (isSmall) {
            setCovering(isHidden ? null : panel);
        } else {
            onChange(before => SetHidden(before, panel, isHidden));
        }
    }

    return <div className="docked-parts" ref={area}>
        {parts.map(({ Name: name, Title: title, TakesFocus: takesFocus, Content: content }) => title === null
            ? <div key={name} className="docked-part" data-part={covering === null ? name : undefined}
                {...FocusAttributes(NameOfPart(parts, name, texts), takesFocus)}
                style={PlaceStyle(PlaceBesideBorders(uncovered, name), covering === null)}>
                {content}
            </div>
            : <DockedPanel key={name} Title={title} Place={PartPlace(shown, name)} Texts={texts}
                StandsFor={covering === name ? main : name} Rows={rowsFor(name)}
                OpenPlace={PlaceBesideBorders(WithOpenPanel(size, arrangement, panels, name), name)}
                OnPress={event => {
                    press(name, event);
                }}
                OnSetHidden={isHidden => {
                    SetPanelHidden(name, isHidden);
                }}>
                {content}
            </DockedPanel>)}
        {dropPlace !== null && <DropArea Place={dropPlace} />}
        {size !== null && <DockedBorders Arrangement={arrangement} Shown={shown} Size={size} OnChange={onChange}
            NameOf={name => NameOfPart(parts, name, texts)} />}
    </div>;
}