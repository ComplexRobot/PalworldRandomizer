/** A language file, whose texts the bundler reads. */
declare module "*.yml" {
    /** The texts of the language, by their names. */
    const texts: Readonly<Record<string, string>>;
    export default texts;
}