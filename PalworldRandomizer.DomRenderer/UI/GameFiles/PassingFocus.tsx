import { type RefObject, useEffectEvent, useLayoutEffect, useRef } from "react";
import { InHiddenCategory } from "../Pages/HiddenCategory.ts";
import { PageAround } from "../Pages/PageAround.ts";
import { FocusedPart } from "../Pages/PageFocus.ts";

/** The selector of the controls that take the focus. */
const _controls = `:is(button, input, select, textarea):enabled:not(${InHiddenCategory})`;

/** The first control after the element on its page that takes the focus, or null without one. */
export function NextControl(element: HTMLElement): HTMLElement | null {
    const controls = PageAround(element)?.querySelectorAll<HTMLElement>(_controls) ?? [];
    return Array.from(controls)
        .find(control => element.compareDocumentPosition(control) === Node.DOCUMENT_POSITION_FOLLOWING) ?? null;
}

/**
 * The reference of an element that goes once its work is over. When it goes with the focus, the control that next
 * finds gets the focus, or the page without one, as FocusedPart says. The focus shows there if it showed before. In a
 * tab that is only hidden the focus stays.
 */
export function usePassingFocus<Shown extends HTMLElement>(isOver: () => boolean,
    next: (element: Shown) => HTMLElement | null): RefObject<Shown | null> {
    const element = useRef<Shown>(null);
    const passOn = useEffectEvent((shown: Shown) => {
        const focused = document.activeElement;

        if (focused !== null && shown.contains(focused) && isOver()) {
            const target = next(shown);
            const page = PageAround(shown);
            (target ?? (page === null ? null : FocusedPart(page)))
                ?.focus({ preventScroll: target === null, focusVisible: focused.matches(":focus-visible") });
        }
    });
    useLayoutEffect(() => {
        const shown = element.current;
        return () => {
            if (shown !== null) {
                passOn(shown);
            }
        };
    }, []);
    return element;
}