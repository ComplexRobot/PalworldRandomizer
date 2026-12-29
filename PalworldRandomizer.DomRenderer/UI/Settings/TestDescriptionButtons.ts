import EnglishTexts from "../../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import { DescriptionButtonWords } from "./DescriptionButtonWords.ts";

/** The name of the button in the row with the label while its long description is cut. */
export function MoreName(label: string): string {
    return `${DescriptionButtonWords(EnglishTexts).More} ${label}`;
}

/** The name of that button while the whole description shows. */
export function LessName(label: string): string {
    return `${DescriptionButtonWords(EnglishTexts).Less} ${label}`;
}