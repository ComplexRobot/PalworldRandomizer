import { type FocusEvent, type MouseEvent, type RefObject, useLayoutEffect, useRef } from "react";
import { KeepFocus } from "./KeepFocus.ts";
import { IsLeftPress } from "./MouseButtons.ts";
import { IsTouchScreen } from "./TouchScreen.ts";

/** The handlers with which a number box selects its number. */
interface INumberSelection {
    /** Takes a press of the mouse. */
    readonly TakePress: (event: MouseEvent<HTMLInputElement>) => void;

    /** Takes the release of the mouse. */
    readonly TakeRelease: (event: MouseEvent<HTMLInputElement>) => void;

    /** Takes the focus that the box gets. */
    readonly TakeFocus: (event: FocusEvent<HTMLInputElement>) => void;

    /** Notes how the box loses the focus. */
    readonly NoteBlur: (event: FocusEvent<HTMLInputElement>) => void;
}

/**
 * Gives the box the focus at the press of the left button and selects its number, so that the user can type another
 * one. The browser would start to select text there, also while the user drags the number. On a touch screen, a tap on
 * a box with the focus stays with the browser, which brings back the on-screen keyboard and selects nothing in a drag.
 * Returns whether the box took the press.
 */
function SelectNumber(event: MouseEvent<HTMLInputElement>): boolean {
    const box = event.currentTarget;

    if (!IsLeftPress(event) || (document.activeElement === box && IsTouchScreen())) {
        return false;
    }

    KeepFocus(event);
    box.focus();
    box.select();
    return true;
}

/**
 * Keeps the whole number of the box with the focus selected while it is at rest, so that a typed number replaces it. At
 * rest, the box has neither an unfinished entry nor a drag. The browser drops the selection each time that the box gets
 * another text. A caret that the user places stays, also when the window loses the focus and gets it back.
 */
export function useNumberSelection(boxRef: RefObject<HTMLInputElement | null>, number: number,
    isAtRest: boolean): INumberSelection {
    const isWindowLeft = useRef(false);
    const isPressTaken = useRef(false);
    useLayoutEffect(() => {
        const box = boxRef.current;

        if (isAtRest && box !== null && document.activeElement === box) {
            box.select();
        }
    }, [boxRef, number, isAtRest]);
    return {
        /** Selects the number at a press that the box takes. */
        TakePress(event) {
            isPressTaken.current = SelectNumber(event);
        },

        /**
         * Keeps the release of such a press from the browser too. Else Chromium can put the caret there and drop the
         * selection, when an earlier press that it took itself was on selected text.
         */
        TakeRelease(event) {
            if (isPressTaken.current) {
                event.preventDefault();
            }

            isPressTaken.current = false;
        },

        /** Selects the number, unless the box only gets the focus back with its window. */
        TakeFocus(event) {
            if (!isWindowLeft.current) {
                event.currentTarget.select();
            }

            isWindowLeft.current = false;
        },

        /** Notes whether the whole window loses the focus. The box then stays the active element. */
        NoteBlur(event) {
            isWindowLeft.current = document.activeElement === event.currentTarget;
        },
    };
}