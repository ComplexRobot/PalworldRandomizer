/** What reads a text of JSON whose writer keeps to the type. The object JSON does that for each type. */
export declare interface IJsonReader<Value> {
    /** The value in the text. */
    parse(text: string): Value;
}