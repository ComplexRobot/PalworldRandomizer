/** The texts of the UI in one language, by the names that the language files give them. */
export type Texts = Readonly<Record<string, string>>;

/** The text of the name. Throws when the language has none. */
export function TextOf(texts: Texts, name: string): string {
    const text = texts[name];

    if (text === undefined) {
        throw new Error(`The language file has no text with the name ${name}.`);
    }

    return text;
}

/** The text of the name with the value in the place of {0}. Throws when the language has no text of the name. */
export function TextWith(texts: Texts, name: string, value: string): string {
    return TextOf(texts, name).replace("{0}", () => value);
}