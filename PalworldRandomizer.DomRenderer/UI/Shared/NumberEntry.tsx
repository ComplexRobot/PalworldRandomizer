import { useState } from "react";
import type { INumberControl } from "./INumberControl.ts";
import { EnteredNumber } from "./NumberRules.ts";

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

/** The entry in the box for the number. It is gone once another number counts or the box is disabled. */
export function useNumberEntry(control: INumberControl): INumberEntry {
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