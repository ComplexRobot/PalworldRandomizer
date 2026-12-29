import { TextOf, type Texts } from "../Texts/Texts.ts";
import type { IDescriptionButtonWords } from "./IDescriptionButtonWords.ts";

/** The words of the button of a long description in the language of the texts. */
export function DescriptionButtonWords(texts: Texts): IDescriptionButtonWords {
    return { More: TextOf(texts, "ShowMoreText"), Less: TextOf(texts, "ShowLessText") };
}