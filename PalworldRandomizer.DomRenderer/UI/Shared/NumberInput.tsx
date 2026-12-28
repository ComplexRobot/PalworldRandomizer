import { type ComponentProps, type MouseEvent, type PointerEventHandler, useEffect, useRef, useState } from "react";
import { useCountedText } from "./CountedText.tsx";
import type { INumberControl } from "./INumberControl.ts";
import { KeepFocus } from "./KeepFocus.ts";
import { IsLeftPress } from "./MouseButtons.ts";
import { NumberDrag } from "./NumberDrag.ts";
import { EnteredNumber, SteppedNumber } from "./NumberRules.ts";
import { DragPressHandler } from "./PointerDrag.ts";
import { IsTouchScreen } from "./TouchScreen.ts";

/** The attributes with which a text box shows a number and takes the input of the user. */
type NumberAttributes = Pick<ComponentProps<"input">, "value" | "onChange" | "onKeyDown" | "onBlur" | "onMouseDown"
    | "onPointerDown" | "onPointerMove">;

/** A text that the user is typing in place of the number that counts. */
interface ITypedNumber {
    /** The number that counts. */
    readonly Value: number;

    /** The text so far. */
    readonly Text: string;
}

/** The drag of a number. */
interface INumberDragState {
    /** The number of the drag so far, or null without a drag. */
    readonly Number: number | null;

    /** Takes a press that may become a drag. */
    readonly TakePress: PointerEventHandler<HTMLElement>;
}

/** What a text box for a number shows and does. */
interface INumberInput {
    /** The number that shows, or that the typed text gives. */
    readonly Number: number;

    /** The attributes of the text box. */
    readonly Attributes: NumberAttributes;
}

/** The key that takes back what the user typed. */
const _escapeKey = "Escape";

/**
 * Gives the box the focus at the press of the left button and selects its number, so that the user can type another
 * one. The browser would start to select text there, also while the user drags the number. On a touch screen, a tap on
 * a box with the focus stays with the browser, which brings back the on-screen keyboard and selects nothing in a drag.
 */
function SelectNumber(event: MouseEvent<HTMLInputElement>): void {
    const box = event.currentTarget;

    if (IsLeftPress(event) && (document.activeElement !== box || !IsTouchScreen())) {
        KeepFocus(event);
        box.focus();
        box.select();
    }
}

/**
 * The drag of the number. At its end, the newest function takes the number, because the press can end the entry in
 * another box, whose number then counts too. The element around the box captures the pointer. A browser first gives a
 * finger to an element inside a text box, and the box itself would seem to lose the finger when it captures it.
 */
function useNumberDrag(number: number, control: INumberControl, take: (number: number) => void): INumberDragState {
    const [dragged, setDragged] = useState<number | null>(null);
    const newestTake = useRef(take);
    useEffect(() => {
        newestTake.current = take;
    });
    return {
        Number: dragged,

        /** Lets the press become a drag, unless the box is disabled. */
        TakePress(event) {
            const captor = event.currentTarget.parentElement ?? event.currentTarget;

            if (control.disabled !== true) {
                DragPressHandler(press => ({
                    Captor: captor,
                    ...NumberDrag(press, number, control, setDragged, last => {
                        newestTake.current(last);
                    }),
                }))(event);
            }
        },
    };
}

/**
 * What a text box for the number shows and does. A drag, an arrow key and a typed text change the number. A typed text
 * counts as useCountedText says, and another number that counts takes its place. While a drag goes on, the box takes no
 * keys.
 */
export function useNumberInput(control: INumberControl): INumberInput {
    const { Value: value, OnChange: onChange, disabled: isDisabled = false } = control;
    const [typed, setTyped] = useState<ITypedNumber | null>(null);
    const typedText = !isDisabled && typed?.Value === value ? typed.Text : null;
    const entered = typedText === null ? value : EnteredNumber(typedText, value, control);

    /** Ends the entry and reports the number if it is a new one. */
    function Take(number: number): void {
        setTyped(null);

        if (!isDisabled && number !== value) {
            onChange(number);
        }
    }

    const { Number: dragged, TakePress: takePress } = useNumberDrag(entered, control, Take);
    const { onBlur, onKeyDown: takeKey } = useCountedText(() => {
        if (typedText !== null) {
            Take(entered);
        }
    });
    const attributes: NumberAttributes = {
        value: dragged === null ? typedText ?? String(value) : String(dragged),
        onBlur,
        onMouseDown: SelectNumber,
        onPointerDown: takePress,
        onPointerMove: takePress,

        /** Keeps what the user types. */
        onChange(event) {
            if (dragged === null) {
                setTyped({ Value: value, Text: event.target.value });
            }
        },

        /** Changes the number by an arrow key, and takes the entry back at Escape and as complete at Enter. */
        onKeyDown(event) {
            if (dragged !== null || event.nativeEvent.isComposing) {
                return;
            }

            const stepped = SteppedNumber(entered, event, control);

            if (stepped !== null) {
                event.preventDefault();
                Take(stepped);
            } else if (event.key === _escapeKey && typedText !== null) {
                event.preventDefault();
                setTyped(null);
            } else {
                takeKey?.(event);
            }
        },
    };
    return { Number: dragged ?? entered, Attributes: attributes };
}