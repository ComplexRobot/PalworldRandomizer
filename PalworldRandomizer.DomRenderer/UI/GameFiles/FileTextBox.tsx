import type { ReactNode } from "react";
import type { IGameFile } from "../Host/IGameFile.js";
import { useTypedText } from "../Shared/TypedText.tsx";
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

/** The text box of a game file. Another file in the box takes the place of a typed text that does not count yet. */
export function FileTextBox(properties: IFileTextBoxProperties): ReactNode {
    const { File: file, Hint: hint, OnType: onType } = properties;
    const [typed, handlers] = useTypedText(file, text => {
        onType?.(text);
        return true;
    });
    return <WrappedTextBox id={properties.Id} value={typed ?? file?.Text ?? ""} placeholder={hint}
        readOnly={onType === null} aria-describedby={properties.DescriptionIds} aria-invalid={properties.IsInvalid}
        {...handlers} />;
}