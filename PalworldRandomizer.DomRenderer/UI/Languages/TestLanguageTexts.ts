import EnglishTexts from "../../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import type { Texts } from "../Texts/Texts.ts";
import type { LanguageTexts } from "./LanguageTexts.ts";

/** The texts of the UI, in English alone. */
export const EnglishAlone: LanguageTexts = Object.fromEntries<Texts>([["en", EnglishTexts]]);