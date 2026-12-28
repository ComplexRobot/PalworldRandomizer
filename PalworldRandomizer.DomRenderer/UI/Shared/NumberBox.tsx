import { type InputHTMLAttributes, type ReactNode, useRef } from "react";
import type { INumberControl } from "./INumberControl.ts";
import { useNumberInput } from "./NumberInput.tsx";
import { LongestLength } from "./NumberRules.ts";

/** What a number box shows and does. */
interface INumberBoxProperties extends INumberControl,
    Pick<InputHTMLAttributes<HTMLInputElement>, "id" | "aria-describedby"> {
    /** The name of the number for a screen reader. */
    readonly "aria-label": string;

    /** The unit, such as %, which stands after the box. Without this member the number has none. */
    readonly Unit?: string;
}

/**
 * A box with a number that the user drags sideways, changes with the arrow keys Up and Down or types. The name of the
 * box holds the unit for a screen reader, because Chromium tells the text of a text box and not its aria-valuetext. The
 * box is as wide as the longest number of its range.
 */
export function NumberBox(properties: INumberBoxProperties): ReactNode {
    const { "aria-label": name, Unit: unit, IsDecimal: isDecimal = false } = properties;
    const box = useRef<HTMLInputElement>(null);
    const { Number: number, Attributes: attributes } = useNumberInput(properties, box);
    return <span className="number-place">
        <input ref={box} type="text" role="spinbutton" className="number-box" id={properties.id}
            aria-label={unit === undefined ? name : `${name} (${unit})`}
            aria-describedby={properties["aria-describedby"]} aria-valuemin={properties.Least}
            aria-valuemax={properties.Greatest} aria-valuenow={number}
            inputMode={isDecimal ? "decimal" : "numeric"} autoComplete="off" size={LongestLength(properties)}
            disabled={properties.disabled} {...attributes} />
        {unit !== undefined && <span className="number-unit" aria-hidden="true">{unit}</span>}
    </span>;
}