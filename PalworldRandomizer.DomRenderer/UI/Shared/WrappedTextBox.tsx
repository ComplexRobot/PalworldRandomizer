import type { ReactNode, TextareaHTMLAttributes } from "react";

/** What a wrapped text box shows and does, as the element of the browser takes it. */
interface IWrappedTextBoxProperties extends TextareaHTMLAttributes<HTMLTextAreaElement> {
    /** The text in the box. */
    readonly value: string;
}

/** A text box for a path or a format, which is as high as the lines of its text, so that a long text shows whole. */
export function WrappedTextBox(properties: IWrappedTextBoxProperties): ReactNode {
    const { value: text, placeholder: hint } = properties;
    return <div className="wrapped-text" data-text={text === "" ? hint : text}>
        <textarea className="text-box" rows={1} spellCheck={false} autoCorrect="off" autoCapitalize="none"
            autoComplete="off" {...properties} />
    </div>;
}