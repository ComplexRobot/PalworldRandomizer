import { type ReactNode, useState } from "react";
import type { IGameFile } from "../Host/IGameFile.js";
import { useCountedText } from "../Shared/CountedText.tsx";
import { WrappedTextBox } from "../Shared/WrappedTextBox.tsx";

/** What the text box of a game file shows and does. */
interface IFileTextBoxProperties {
    /** The id of the text box, by which its label names it. */
    readonly Id: string;

    /** The ids of the elements that describe the file and tell what is wrong with it, with a space between them. */
    readonly DescriptionIds: string;

    /** The file whose text shows, or null for none. */
    readonly File: IGameFile | null;

    /** Whether the app cannot open the file. */
    readonly IsInvalid: boolean;

    /** What the empty text box says. */
    readonly Hint: string;

    /** Takes the text that the user typed, or is null when the user can type none. */
    readonly OnType: ((text: string) => void) | null;
}

/** A text that the user is typing in place of that of a file. */
interface ITypedText {
    /** The file, or null for an empty box. */
    readonly File: IGameFile | null;

    /** The text so far. */
    readonly Text: string;
}

/**
 * The text box of a game file. Another file in the box takes the place of a typed text that does not count yet. A typed
 * text ends once it counts, so that it cannot come back when another tab empties the box.
 */
export function FileTextBox(properties: IFileTextBoxProperties): ReactNode {
    const { File: file, Hint: hint, OnType: onType } = properties;
    const [typed, setTyped] = useState<ITypedText | null>(null);
    const newText = typed?.File === file ? typed.Text : null;
    const text = newText ?? file?.Text ?? "";
    const handlers = useCountedText(() => {
        if (newText !== null) {
            setTyped(null);
            onType?.(newText);
        }
    });
    return <WrappedTextBox id={properties.Id} value={text} placeholder={hint} readOnly={onType === null}
        aria-describedby={properties.DescriptionIds} aria-invalid={properties.IsInvalid} onChange={event => {
            setTyped({ File: file, Text: event.target.value.replaceAll("\n", "") });
        }} {...handlers} />;
}