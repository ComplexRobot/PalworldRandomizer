import { type TextareaHTMLAttributes, useState } from "react";
import { useCountedText } from "./CountedText.tsx";

/** The handlers of a text box in which the user types. */
type TypingHandlers = Pick<TextareaHTMLAttributes<HTMLTextAreaElement>, "onChange" | "onKeyDown" | "onBlur">;

/** What the text in a text box comes from, or null for a box without a text of its own. */
type TextSource = string | object | null;

/** A text that the user is typing in place of that of a source. */
interface ITypedText {
    /** The source whose text the text box showed before. */
    readonly Source: TextSource;

    /** The text so far. */
    readonly Text: string;
}

/**
 * The text that the user is typing in place of that of the source, or null while the text box shows that of the source,
 * and the handlers of the text box. A line break does not get into the text. When the text counts, take gets it and
 * tells whether it is good, and a text that is not good stays. Another source takes the place of a text that does not
 * count yet. A good text ends once it counts, so that it cannot come back when another tab brings the source back.
 */
export function useTypedText(source: TextSource,
    take: (text: string) => boolean): readonly [string | null, TypingHandlers] {
    const [typed, setTyped] = useState<ITypedText | null>(null);
    const text = typed?.Source === source ? typed.Text : null;
    const handlers = useCountedText(() => {
        if (text !== null && take(text)) {
            setTyped(null);
        }
    });
    return [text, {
        ...handlers,

        /** Takes the text so far. */
        onChange(event) {
            setTyped({ Source: source, Text: event.target.value.replaceAll("\n", "") });
        },
    }];
}