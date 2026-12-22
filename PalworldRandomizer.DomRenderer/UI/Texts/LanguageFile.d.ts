/** The file that lists the languages of the app, which the bundler reads. It matches the next pattern too. */
declare module "*/Languages.yml" {
    /** A language that the user can choose. */
    export interface ILanguage {
        /** The code of the language, by which the settings and the name of its language file name it. */
        readonly code: string;

        /** The two-letter code of the country whose flag stands for the language. */
        readonly country: string;

        /** The name of the language, written in that language. */
        readonly name: string;
    }

    /** The languages in the order in which the app lists them. */
    const languages: readonly ILanguage[];
    export default languages;
}

/** A language file, whose texts the bundler reads. */
declare module "*.yml" {
    /** The texts of the language, by their names. */
    const texts: Readonly<Record<string, string>>;
    export default texts;
}

/** The folder of the language files, which the bundler reads. */
declare module "*/Metadata/Locales" {
    /** The texts of each language that has a file, by the code of the language and then by their names. */
    const languageTexts: Readonly<Record<string, Readonly<Record<string, string>>>>;
    export default languageTexts;
}