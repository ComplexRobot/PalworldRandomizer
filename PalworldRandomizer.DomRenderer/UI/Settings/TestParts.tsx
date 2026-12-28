import type { IRowPart } from "./IRowPart.ts";

/** A part of a row with a plain number box, which stands for the control of the page. */
export function NumberPart(caption: string, value: number, isDisabled = false): IRowPart {
    return {
        Caption: caption,
        IsDisabled: isDisabled,
        Draw: attributes => <input type="number" {...attributes} defaultValue={value} />,
    };
}