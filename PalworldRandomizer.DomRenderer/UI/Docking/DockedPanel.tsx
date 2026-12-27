import { type MouseEvent, type ReactNode, useId, useLayoutEffect, useRef, useState } from "react";
import type { Texts } from "../Texts/Texts.ts";
import type { Arrangement } from "./Arrangement.ts";
import type { ArrangementChange } from "./ArrangementChange.ts";
import { SetHidden } from "./ArrangementRules.ts";
import { DropArea } from "./DropArea.tsx";
import type { IDockedPart } from "./IDockedPart.ts";
import type { IDockPlace } from "./IDockPlace.ts";
import { MovePart } from "./MoveRules.ts";
import { PanelHeader } from "./PanelHeader.tsx";
import { OpenPlace, PartPlace } from "./PartPlaces.ts";
import { PlaceStyle } from "./PlaceStyle.ts";

/** What a docked panel shows and does. */
interface IDockedPanelProperties {
    /** What the panel holds. */
    readonly children: ReactNode;

    /** The name of the panel in the arrangement. */
    readonly Name: string;

    /** The title of the panel. */
    readonly Title: string;

    /** The arrangement that holds the panel. */
    readonly Arrangement: Arrangement;

    /** All parts of the arrangement, whose titles name the places beside them. */
    readonly Parts: readonly IDockedPart[];

    /** The texts of the UI. */
    readonly Texts: Texts;

    /** Makes the change to the arrangement. */
    readonly OnChange: (change: ArrangementChange) => void;
}

/**
 * A panel under a header with its title and a button that hides it, and the strip that stands in its place while it is
 * hidden. Both are always there, so that the panel keeps what it holds. The one that goes hands the focus to the other.
 * The user moves the panel by a drag of its header or by the menu in it. During a drag, a highlighted area shows the
 * place that the panel gets.
 */
export function DockedPanel(properties: IDockedPanelProperties): ReactNode {
    const { Name: name, Title: title, Arrangement: arrangement, OnChange: onChange } = properties;
    const titleId = useId();
    const panel = useRef<HTMLElement>(null);
    const hideButton = useRef<HTMLButtonElement>(null);
    const strip = useRef<HTMLButtonElement>(null);
    const { Place: place, Strip: stripKind } = PartPlace(arrangement, name);
    const [aimed, setAimed] = useState<IDockPlace | null>(null);
    const isHidden = stripKind !== null;
    useLayoutEffect(() => {
        const left = isHidden ? panel.current : strip.current;
        const entered = isHidden ? strip.current : hideButton.current;

        if (left?.contains(document.activeElement)) {
            entered?.focus({ preventScroll: true });
        }
    }, [isHidden]);

    /** Hides or opens the panel. The clicked button first takes the focus, which WebKit does not give it. */
    function Change(event: MouseEvent<HTMLButtonElement>, hides: boolean): void {
        event.currentTarget.focus({ preventScroll: true });
        onChange(before => SetHidden(before, name, hides));
    }

    return <>
        <button type="button" className="panel-strip" aria-expanded={false} data-strip={stripKind}
            data-part={isHidden ? name : undefined} style={PlaceStyle(place, isHidden)} ref={strip} onClick={event => {
                Change(event, false);
            }}>
            <span className="panel-strip-title">{title}</span>
        </button>
        <section className="docked-panel" aria-labelledby={titleId} data-part={isHidden ? undefined : name} ref={panel}
            style={PlaceStyle(OpenPlace(arrangement, name), !isHidden)}>
            <PanelHeader Name={name} Title={title} TitleId={titleId} HideButton={hideButton} Arrangement={arrangement}
                Parts={properties.Parts} Texts={properties.Texts} OnAim={setAimed} OnChange={onChange}
                OnHide={event => {
                    Change(event, true);
                }} />
            <div className="panel-body">{properties.children}</div>
        </section>
        {aimed !== null && <DropArea Place={PartPlace(MovePart(arrangement, name, aimed), name).Place} />}
    </>;
}