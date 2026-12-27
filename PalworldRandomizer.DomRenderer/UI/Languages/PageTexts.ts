import LanguageTexts from "../../../PalworldRandomizer.Core/Metadata/Locales";
import type { Texts } from "../Texts/Texts.ts";
import { TextsIn } from "./LanguageTexts.ts";

/** The texts of the app in the language that the page states, which is that of the UI once it shows. */
export function PageTexts(): Texts {
    return TextsIn(LanguageTexts, document.documentElement.lang);
}