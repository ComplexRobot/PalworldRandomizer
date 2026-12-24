import type { Texts } from "../Texts/Texts.ts";
import type { ILanguage } from "./ILanguage.ts";

/** The code of English, the language of a first start, whose texts stand in for those that another language lacks. */
export const English = "en";

/** The texts of each language that has a file, by the code of the language. */
export type LanguageTexts = Readonly<Record<string, Texts>>;

/** The language of the code, or English when the list holds no such language. Throws when it holds no English. */
export function CurrentLanguage(languages: readonly ILanguage[], code: string): ILanguage {
    const current = [code, English].map(wanted => languages.find(language => language.code === wanted))
        .find(language => language !== undefined);

    if (current === undefined) {
        throw new Error("The language list holds no English.");
    }

    return current;
}

/** The texts of the language of the code, with the English text in place of each that it lacks. */
export function TextsIn(languageTexts: LanguageTexts, code: string): Texts {
    return { ...languageTexts[English], ...languageTexts[code] };
}

/** The code of the language that TextsIn gives for the code, which is English for a language without a file. */
export function TextsLanguage(languageTexts: LanguageTexts, code: string): string {
    return languageTexts[code] === undefined ? English : code;
}