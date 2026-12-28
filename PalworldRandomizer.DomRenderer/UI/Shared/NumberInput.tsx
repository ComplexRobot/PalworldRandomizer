import {
    type ComponentProps, type KeyboardEvent, type KeyboardEventHandler, type RefObject, useEffect, useEffectEvent,
} from "react";
import { useCountedText } from "./CountedText.tsx";
import { EnterKey } from "./EnterKey.ts";
import { EscapeKey } from "./EscapeKey.ts";
import type { INumberControl } from "./INumberControl.ts";
import { useNumberDrag } from "./NumberDragging.tsx";
import { useNumberEntry } from "./NumberEntry.tsx";
import { WatchNumberDrags } from "./NumberEvents.ts";
import { SteppedNumber } from "./NumberRules.ts";
import { useNumberSelection } from "./NumberSelection.tsx";

/** The attributes with which a text box shows a number and takes the input of the user. */
type NumberAttributes = Pick<ComponentProps<"input">, "value" | "onChange" | "onKeyDown" | "onFocus" | "onBlur"
    | "onMouseDown" | "onMouseUp" | "onPointerDown" | "onPointerMove">;

/** What a text box for a number shows and does. */
interface INumberInput {
    /** The number that shows, or that the typed text gives. */
    readonly Number: number;

    /** The attributes of the text box. */
    readonly Attributes: NumberAttributes;
}

/** The keys that end an entry. */
const _endKeys: readonly string[] = [EnterKey, EscapeKey];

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
 * Changes the number by an arrow key, and takes the entry back at Escape. Hands every other key to the handler, which
 * takes the entry as complete at Enter.
 */
function TakeKey(event: KeyboardEvent<HTMLInputElement>, entry: ReturnType<typeof useNumberEntry>,
    control: INumberControl, countAtKey: KeyboardEventHandler<HTMLInputElement> | undefined): void {
    const stepped = SteppedNumber(entry.Number, event, control);

    if (stepped !== null) {
        event.preventDefault();
        entry.Take(stepped);
    } else if (event.key === EscapeKey && entry.Text !== null) {
        event.preventDefault();
        entry.Drop();
    } else {
        countAtKey?.(event);
    }

    if (stepped !== null || _endKeys.includes(event.key)) {
        event.currentTarget.select();
    }
}

/**
 * What the text box of the reference shows and does for the number. A drag, an arrow key and a typed text change the
 * number. A typed text counts as useCountedEntry says, and another number that counts takes its place. While a drag
 * goes on, the box takes no keys. At rest, its whole number is selected as useNumberSelection says.
 */
export function useNumberInput(control: INumberControl, boxRef: RefObject<HTMLInputElement | null>): INumberInput {
    const entry = useNumberEntry(control);
    const { Text: text, Number: entered } = entry;
    const { Number: dragged, IsHeld: isHeld, TakePress: takePress } = useNumberDrag(entered, control, entry.Take);
    const isAtRest = text === null && dragged === null && !isHeld;
    const selection = useNumberSelection(boxRef, control.Value, isAtRest);
    const { onBlur: countAtBlur, onKeyDown: countAtKey } = useCountedEntry(() => {
        if (text !== null) {
            entry.Take(entered);
        }
    });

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
                entry.TakeText(event.target.value);
            }
        },

        /** Takes a key, but none during a drag or while several keys compose a character. */
        onKeyDown(event) {
            if (dragged === null && !event.nativeEvent.isComposing) {
                TakeKey(event, entry, control, countAtKey);
            }
        },
    };
    return { Number: dragged ?? entered, Attributes: attributes };
}