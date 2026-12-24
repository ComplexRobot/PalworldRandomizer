import { type ComponentProps, type ReactNode, useState } from "react";
import { PressHandlers } from "./PressHandlers.ts";

/** What a press button shows and does: the attributes of a button of HTML and its action. */
interface IPressButtonProperties extends Omit<ComponentProps<"button">, "type" | "onMouseDown" | "onClick"> {
    /** Acts once on each press of the button, by a pointer or by the keyboard. */
    readonly OnPress: (isByPointer: boolean) => void;
}

/** A button that acts on the press of the left mouse button, and not on its release. */
export function PressButton(properties: IPressButtonProperties): ReactNode {
    const { OnPress: onPress, ...attributes } = properties;
    const [handlers] = useState(() => new PressHandlers());
    return <button type="button" {...attributes}
        onMouseDown={event => {
            handlers.OnMouseDown(event.nativeEvent, onPress);
        }}
        onClick={event => {
            handlers.OnClick(event.nativeEvent, onPress);
        }} />;
}