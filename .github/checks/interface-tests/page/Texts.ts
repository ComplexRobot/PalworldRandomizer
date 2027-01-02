import Languages from "../../../../PalworldRandomizer.Core/Metadata/Locales";
import { TextWith } from "../../../../PalworldRandomizer.DomRenderer/UI/Texts/Texts.ts";

/** The text of the name in the language of the page, with the value in its gap. */
export function Words(name: string, value = "{0}"): string {
    const texts = Languages[document.documentElement.lang];

    if (texts === undefined) {
        throw new Error(`The app has no language ${document.documentElement.lang}.`);
    }

    return TextWith(texts, name, value);
}