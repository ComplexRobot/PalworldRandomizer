import { type MouseEvent, type ReactNode, useId, useLayoutEffect, useRef } from "react";
import { SymbolText } from "../Shared/SymbolText.tsx";
import { TextWith, type Texts } from "../Texts/Texts.ts";
import type { Arrangement } from "./Arrangement.ts";
import type { ArrangementChange } from "./ArrangementChange.ts";
import { SetHidden } from "./ArrangementRules.ts";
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

    /** The texts of the UI. */
    readonly Texts: Texts;

    /** Makes the change to the arrangement. */
    readonly OnChange: (change: ArrangementChange) => void;
}

/**
 * A panel under a header with its title and a button that hides it, and the strip that stands in its place while it is
 * hidden. Both are always there, so that the panel keeps what it holds. The one that goes hands the focus to the other.
 */
export function DockedPanel(properties: IDockedPanelProperties): ReactNode {
    const { Name: name, Title: title, Arrangement: arrangement, OnChange: onChange } = properties;
    const titleId = useId();
    const panel = useRef<HTMLElement>(null);
    const hideButton = useRef<HTMLButtonElement>(null);
    const strip = useRef<HTMLButtonElement>(null);
    const { Place: place, Strip: stripKind } = PartPlace(arrangement, name);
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
            style={PlaceStyle(place, isHidden)} ref={strip} onClick={event => {
                Change(event, false);
            }}>
            <span className="panel-strip-title">{title}</span>
        </button>
        <section className="docked-panel" aria-labelledby={titleId} ref={panel}
            style={PlaceStyle(OpenPlace(arrangement, name), !isHidden)}>
            <div className="panel-header">
                <h2 className="panel-title" id={titleId}>{title}</h2>
                <button type="button" className="flat-button" ref={hideButton}
                    aria-label={TextWith(properties.Texts, "HidePanelButtonName", title)} onClick={event => {
                        Change(event, true);
                    }}>
                    <SymbolText Name="Subtract" />
                </button>
            </div>
            <div className="panel-body">{properties.children}</div>
        </section>
    </>;
}