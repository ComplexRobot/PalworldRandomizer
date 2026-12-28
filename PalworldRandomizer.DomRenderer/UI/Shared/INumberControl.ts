import type { InputHTMLAttributes } from "react";
import type { INumberRange } from "./INumberRange.ts";

/** A number that the user changes, and what follows. */
export interface INumberControl extends INumberRange, Pick<InputHTMLAttributes<HTMLInputElement>, "disabled"> {
    /** The number that counts. */
    readonly Value: number;

    /** Takes each new number once the change is complete. */
    readonly OnChange: (value: number) => void;
}