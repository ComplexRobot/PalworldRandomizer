import { TextOf, type Texts } from "../Texts/Texts.ts";
import type { IDescriptionLinkWords } from "./IDescriptionLinkWords.ts";

/** The words of the link of a long description in the language of the texts. */
export function DescriptionLinkWords(texts: Texts): IDescriptionLinkWords {
    return { More: TextOf(texts, "MoreLinkText"), Less: TextOf(texts, "LessLinkText") };
}