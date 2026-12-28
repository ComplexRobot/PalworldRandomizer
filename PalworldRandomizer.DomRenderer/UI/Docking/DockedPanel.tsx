import { type MouseEvent, type PointerEvent, type ReactNode, useId, useLayoutEffect, useRef, useState } from "react";
import type { IPopUpRow } from "../PopUps/IPopUpRow.ts";
import { DropSecondClick } from "../Shared/SecondClick.ts";
import type { Texts } from "../Texts/Texts.ts";
import type { IPartPlace } from "./IPartPlace.ts";
import type { IPlace } from "./IPlace.ts";
import { PanelFocus } from "./PanelFocus.ts";
import { PanelHeader } from "./PanelHeader.tsx";
import { PlaceStyle } from "./PlaceStyle.ts";

/** What a docked panel shows and does. */
interface IDockedPanelProperties {
    /** What the panel holds. */
    readonly children: ReactNode;

    /** The title of the panel. */
    readonly Title: string;

    /** The name of the part of the arrangement in whose place the panel or its strip stands. */
    readonly StandsFor: string | undefined;

    /** The rows of the menu that moves the panel. */
    readonly Rows: readonly IPopUpRow[];

    /** Where the panel or its strip stands. */
    readonly Place: IPartPlace;

    /** The place that the panel has while it is open, which it keeps while it is hidden. */
    readonly OpenPlace: IPlace;

    /** The texts of the UI. */
    readonly Texts: Texts;

    /** Hides the panel or opens it again. */
    readonly OnSetHidden: (isHidden: boolean) => void;

    /** Takes each press and each move of a pointer on the header beside its buttons. A press may become a drag. */
    readonly OnPress: (event: PointerEvent<HTMLElement>) => void;
}

/**
 * A panel under a header that moves and hides it, and the strip that stands in its place while it is hidden. Both are
 * always there, so that the panel keeps what it holds. The one that goes hands the focus to the other.
 */
export function DockedPanel(properties: IDockedPanelProperties): ReactNode {
    const { Title: title, StandsFor: standsFor, OnSetHidden: onSetHidden } = properties;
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

    /**
     * Hides or opens the panel, which puts something else under the pointer. The clicked button first takes the focus,
     * which WebKit does not give it.
     */
    function SetHidden(event: MouseEvent<HTMLButtonElement>, hides: boolean): void {
        DropSecondClick(event.nativeEvent);
        event.currentTarget.focus({ preventScroll: true });
        onSetHidden(hides);
    }

    return <>
        <button type="button" className="panel-strip" aria-expanded={false} data-strip={stripKind}
            data-part={isHidden ? standsFor : undefined} style={PlaceStyle(place, isHidden)} ref={strip}
            onClick={event => {
                SetHidden(event, false);
            }}>
            <span className="panel-strip-title">{title}</span>
        </button>
        <section className="docked-panel" aria-labelledby={titleId} data-part={isHidden ? undefined : standsFor}
            ref={panel} style={PlaceStyle(properties.OpenPlace, !isHidden)}>
            <PanelHeader Title={title} TitleId={titleId} HideButton={hideButton} Rows={properties.Rows}
                Texts={properties.Texts} OnPress={properties.OnPress} OnHide={event => {
                    SetHidden(event, true);
                }} />
            <div className="panel-body" ref={body}>{properties.children}</div>
        </section>
    </>;
}