import { type MouseEvent, type ReactNode, useId, useLayoutEffect, useRef, useState } from "react";
import { SymbolText } from "../Shared/SymbolText.tsx";
import { TextWith, type Texts } from "../Texts/Texts.ts";
import type { IPartPlace } from "./IPartPlace.ts";
import type { IPlace } from "./IPlace.ts";
import { PanelFocus } from "./PanelFocus.ts";
import { PlaceStyle } from "./PlaceStyle.ts";

/** What a docked panel shows and does. */
interface IDockedPanelProperties {
    /** What the panel holds. */
    readonly children: ReactNode;

    /** The title of the panel. */
    readonly Title: string;

    /** Where the panel or its strip stands. */
    readonly Place: IPartPlace;

    /** The place that the panel has while it is open, which it keeps while it is hidden. */
    readonly OpenPlace: IPlace;

    /** The texts of the UI. */
    readonly Texts: Texts;

    /** Hides the panel or opens it again. */
    readonly OnHide: (isHidden: boolean) => void;
}

/**
 * A panel under a header with its title and a button that hides it, and the strip that stands in its place while it is
 * hidden. Both are always there, so that the panel keeps what it holds. The one that goes hands the focus to the other.
 */
export function DockedPanel(properties: IDockedPanelProperties): ReactNode {
    const { Title: title, OnHide: onHide } = properties;
    const titleId = useId();
    const panel = useRef<HTMLElement>(null);
    const hideButton = useRef<HTMLButtonElement>(null);
    const strip = useRef<HTMLButtonElement>(null);
    const body = useRef<HTMLDivElement>(null);
    const [focus] = useState(() => new PanelFocus());
    const { Place: place, Strip: stripKind } = properties.Place;
    const isHidden = stripKind !== null;
    useLayoutEffect(() => body.current === null ? undefined : focus.Note(body.current), [focus]);
    useLayoutEffect(() => {
        if (isHidden) {
            focus.Leave(panel.current, strip.current);
        } else {
            focus.Enter(strip.current, hideButton.current);
        }
    }, [focus, isHidden]);

    /** Hides or opens the panel. The clicked button first takes the focus, which WebKit does not give it. */
    function Change(event: MouseEvent<HTMLButtonElement>, hides: boolean): void {
        event.currentTarget.focus({ preventScroll: true });
        onHide(hides);
    }

    return <>
        <button type="button" className="panel-strip" aria-expanded={false} data-strip={stripKind}
            style={PlaceStyle(place, isHidden)} ref={strip} onClick={event => {
                Change(event, false);
            }}>
            <span className="panel-strip-title">{title}</span>
        </button>
        <section className="docked-panel" aria-labelledby={titleId} ref={panel}
            style={PlaceStyle(properties.OpenPlace, !isHidden)}>
            <div className="panel-header">
                <h2 className="panel-title" id={titleId}>{title}</h2>
                <button type="button" className="flat-button" ref={hideButton}
                    aria-label={TextWith(properties.Texts, "HidePanelButtonName", title)} onClick={event => {
                        Change(event, true);
                    }}>
                    <SymbolText Name="Subtract" />
                </button>
            </div>
            <div className="panel-body" ref={body}>{properties.children}</div>
        </section>
    </>;
}