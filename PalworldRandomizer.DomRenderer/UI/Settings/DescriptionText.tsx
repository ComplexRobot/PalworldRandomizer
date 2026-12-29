import type { ReactNode } from "react";
import { DescriptionBlocks } from "./DescriptionBlocks.ts";

/** What a whole description shows. */
interface IDescriptionTextProperties {
    /** The description, whose paragraphs and lists DescriptionBlocks.ts tells apart. */
    readonly Description: string;
}

/** The paragraphs and lists of a whole description. */
export function DescriptionText({ Description: description }: IDescriptionTextProperties): ReactNode {
    return DescriptionBlocks(description).map(({ IsList: isList, Texts: texts }) => isList
        ? <ul key={texts.join()}>{texts.map(text => <li key={text}>{text}</li>)}</ul>
        : <p key={texts.join()}>{texts}</p>);
}