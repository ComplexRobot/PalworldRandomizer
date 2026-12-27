import { type ReactNode, useEffect, useEffectEvent, useState } from "react";
import type { IGameFile } from "../Host/IGameFile.js";

/** What the text box of a game file shows and does. */
interface IFileTextBoxProperties {
    /** The id of the text box, by which its label names it. */
    readonly Id: string;

    /** The id of the element that describes the file. */
    readonly DescriptionId: string;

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
 * The text box of a game file, which is as high as the lines of its text, so that a long path shows whole. A typed text
 * counts once the user presses Enter or leaves the text box, also for another tab, but not for another window, from
 * which the user may bring the rest of the path. Another file in the box takes the place of a text that does not count
 * yet.
 */
export function FileTextBox(properties: IFileTextBoxProperties): ReactNode {
    const { File: file, Hint: hint, OnType: onType } = properties;
    const [typed, setTyped] = useState<ITypedText | null>(null);
    const newText = typed?.File === file ? typed.Text : null;
    const text = newText ?? file?.Text ?? "";

    /** Hands on the text that the user typed, if any. */
    function TakeText(): void {
        if (newText !== null) {
            onType?.(newText);
        }
    }

    const takeLastText = useEffectEvent(TakeText);
    useEffect(() => () => {
        takeLastText();
    }, []);
    return <div className="file-text" data-text={text === "" ? hint : text}>
        <textarea id={properties.Id} className="text-box" rows={1} value={text} placeholder={hint}
            readOnly={onType === null} aria-describedby={properties.DescriptionId} aria-invalid={properties.IsInvalid}
            spellCheck={false} autoCorrect="off" autoCapitalize="none" autoComplete="off"
            onChange={event => {
                setTyped({ File: file, Text: event.target.value.replaceAll("\n", "") });
            }}
            onKeyDown={event => {
                if (event.key === "Enter" && !event.nativeEvent.isComposing) {
                    event.preventDefault();
                    TakeText();
                }
            }}
            onBlur={event => {
                if (document.activeElement !== event.currentTarget) {
                    TakeText();
                }
            }} />
    </div>;
}