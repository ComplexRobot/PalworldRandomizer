import type { ComponentProps, ReactNode } from "react";

/** A button with a frame, which takes the attributes of a button of HTML. */
export function FramedButton(properties: Omit<ComponentProps<"button">, "type" | "className">): ReactNode {
    return <button {...properties} type="button" className="flat-button framed-button" />;
}