import {
    type ComponentProps, type KeyboardEvent, type PointerEventHandler, type RefObject, useEffect, useEffectEvent,
    useLayoutEffect, useRef, useState,
} from "react";
import { flushSync } from "react-dom";
import { useCountedText } from "./CountedText.tsx";
import type { INumberControl } from "./INumberControl.ts";
import type { INumberRange } from "./INumberRange.ts";
import type { IPoint } from "./IPoint.ts";
import type { IPointerDrag } from "./IPointerDrag.ts";
import { NumberDrag } from "./NumberDrag.ts";
import { TellNumberDrag, WatchNumberDrags } from "./NumberEvents.ts";
import { EnteredNumber, SteppedNumber } from "./NumberRules.ts";
import { useNumberSelection } from "./NumberSelection.tsx";
import { DragPressHandler } from "./PointerDrag.ts";
import { WatchRelease } from "./WatchRelease.ts";

/** The attributes with which a text box shows a number and takes the input of the user. */
type NumberAttributes = Pick<ComponentProps<"input">, "value" | "onChange" | "onKeyDown" | "onFocus" | "onBlur"
    | "onMouseDown" | "onMouseUp" | "onPointerDown" | "onPointerMove">;

/** A text that the user is typing in place of the number that counts. */
interface ITypedNumber {
    /** The number that counts. */
    readonly Value: number;

    /** The text so far. */
    readonly Text: string;
}

/** The entry in a number box. */
interface INumberEntry {
    /** The text that the user is typing, or null without an unfinished entry. */
    readonly Text: string | null;

    /** The number that the text gives, or the one that counts. */
    readonly Number: number;

    /** Takes another text that the user typed. */
    readonly TakeText: (text: string) => void;

    /** Takes the entry back. */
    readonly Drop: () => void;

    /** Takes a new number in place of the entry. */
    readonly Take: (number: number) => void;
}

/** What the box has as of its last drawing. */
interface IDrawnNumber {
    /** The number that shows, or that the typed text gives. */
    readonly Number: number;

    /** The numbers that the user can choose from. */
    readonly Range: INumberRange;

    /** Takes a new number. */
    readonly Take: (number: number) => void;
}

/** The drag of a number. */
interface INumberDragState {
    /** The number of the drag so far, or null without a drag. */
    readonly Number: number | null;

    /** Whether the button is still down after Escape ended a drag. */
    readonly IsHeld: boolean;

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

/** The keys that end an entry. */
const _endKeys: readonly string[] = ["Enter", _escapeKey];

/**
 * The handlers that tell when a typed text counts: when useCountedText says so, and when the drag of another number
 * starts. A finger that drags leaves the focus in the box with the text.
 */
function useCountedEntry(takeEntry: () => void): ReturnType<typeof useCountedText> {
    const takeAtDrag = useEffectEvent(takeEntry);
    useEffect(() => WatchNumberDrags(() => {
        takeAtDrag();
    }), []);
    return useCountedText(takeEntry);
}

/**
 * The drag of the number. When it starts, an unfinished entry in another box counts first, which can change the number
 * and its limits. So the drag starts from what the box has after that, and at its end the newest function takes the
 * number. The element around the box captures the pointer. A browser first gives a finger to an element inside a text
 * box, and the box itself would seem to lose the finger when it captures it.
 */
function useNumberDrag(number: number, control: INumberControl, take: (number: number) => void): INumberDragState {
    const [dragged, setDragged] = useState<number | null>(null);
    const [isHeld, setIsHeld] = useState(false);
    const drawn = useRef<IDrawnNumber>({ Number: number, Range: control, Take: take });
    useLayoutEffect(() => {
        drawn.current = { Number: number, Range: control, Take: take };
    });
    useLayoutEffect(() => isHeld ? WatchRelease(() => {
        setIsHeld(false);
    }) : undefined, [isHeld]);

    /** The drag of the number in the box that a press at the point may become. */
    function DragFrom(press: IPoint, box: HTMLElement): IPointerDrag {
        const drag = NumberDrag(press, () => {
            flushSync(() => {
                TellNumberDrag(box);
            });
            return drawn.current;
        }, setDragged, last => {
            drawn.current.Take(last);
        });
        return {
            ...drag,
            Captor: box.parentElement ?? box,

            /** Ends the drag, and notes whether its button is still down. */
            End(ending) {
                drag.End(ending);
                setIsHeld(ending === "Escaped");
            },
        };
    }

    return {
        Number: dragged,
        IsHeld: isHeld,

        /** Lets the press become a drag, unless the box is disabled. */
        TakePress(event) {
            const box = event.currentTarget;

            if (control.disabled !== true) {
                DragPressHandler(press => DragFrom(press, box))(event);
            }
        },
    };
}

/** The entry in the box for the number. It is gone once another number counts or the box is disabled. */
function useNumberEntry(control: INumberControl): INumberEntry {
    const { Value: value, OnChange: onChange, disabled: isDisabled = false } = control;
    const [typed, setTyped] = useState<ITypedNumber | null>(null);
    const text = !isDisabled && typed?.Value === value ? typed.Text : null;
    return {
        Text: text,
        Number: text === null ? value : EnteredNumber(text, value, control),

        /** Keeps the text with the number that counts now. */
        TakeText(newText) {
            setTyped({ Value: value, Text: newText });
        },

        /** Ends the entry without a report. */
        Drop() {
            setTyped(null);
        },

        /** Ends the entry and reports the number if it is a new one. */
        Take(number) {
            setTyped(null);

            if (!isDisabled && number !== value) {
                onChange(number);
            }
        },
    };
}

/**
 * What the text box of the reference shows and does for the number. A drag, an arrow key and a typed text change the
 * number. A typed text counts as useCountedEntry says, and another number that counts takes its place. While a drag
 * goes on, the box takes no keys. At rest, its whole number is selected as useNumberSelection says.
 */
export function useNumberInput(control: INumberControl, boxRef: RefObject<HTMLInputElement | null>): INumberInput {
    const { Text: text, Number: entered, TakeText: takeText, Drop: drop, Take: take } = useNumberEntry(control);
    const { Number: dragged, IsHeld: isHeld, TakePress: takePress } = useNumberDrag(entered, control, take);
    const isAtRest = text === null && dragged === null && !isHeld;
    const selection = useNumberSelection(boxRef, control.Value, isAtRest);
    const { onBlur: countAtBlur, onKeyDown: countAtKey } = useCountedEntry(() => {
        if (text !== null) {
            take(entered);
        }
    });

    /** Changes the number by an arrow key, and takes the entry back at Escape and as complete at Enter. */
    function TakeKey(event: KeyboardEvent<HTMLInputElement>): void {
        const stepped = SteppedNumber(entered, event, control);

        if (stepped !== null) {
            event.preventDefault();
            take(stepped);
        } else if (event.key === _escapeKey && text !== null) {
            event.preventDefault();
            drop();
        } else {
            countAtKey?.(event);
        }

        if (stepped !== null || _endKeys.includes(event.key)) {
            event.currentTarget.select();
        }
    }

    const attributes: NumberAttributes = {
        value: dragged === null ? text ?? String(control.Value) : String(dragged),
        onFocus: selection.TakeFocus,
        onMouseDown: selection.TakePress,
        onMouseUp: selection.TakeRelease,
        onPointerDown: takePress,
        onPointerMove: takePress,

        /** Lets the entry count when the user leaves the box. */
        onBlur(event) {
            selection.NoteBlur(event);
            countAtBlur?.(event);
        },

        /** Keeps what the user types. */
        onChange(event) {
            if (dragged === null) {
                takeText(event.target.value);
            }
        },

        /** Takes a key, but none during a drag or while several keys compose a character. */
        onKeyDown(event) {
            if (dragged === null && !event.nativeEvent.isComposing) {
                TakeKey(event);
            }
        },
    };
    return { Number: dragged ?? entered, Attributes: attributes };
}