import LanguageTexts from "../../PalworldRandomizer.Core/Metadata/Locales";
import { TextsIn } from "../UI/Languages/LanguageTexts.ts";
import type { Texts } from "../UI/Texts/Texts.ts";

/** The texts of the app in the language that the page states, which is that of the UI once it shows. */
export function PageTexts(): Texts {
    return TextsIn(LanguageTexts, document.documentElement.lang);
}