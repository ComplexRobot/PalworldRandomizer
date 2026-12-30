import Languages from "../../../../PalworldRandomizer.Core/Metadata/Locales";

/** The text of the name in the language of the page, with the value in its gap. */
export function Words(name: string, value = "{0}"): string {
    const text = Languages[document.documentElement.lang]?.[name];

    if (text === undefined) {
        throw new Error(`The language ${document.documentElement.lang} has no text ${name}.`);
    }

    return text.replace("{0}", value);
}