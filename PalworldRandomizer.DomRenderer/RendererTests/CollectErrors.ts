/** The errors that something under test logged. */
interface ICollectedErrors {
    /** The text of each error, the first one first. */
    readonly Texts: readonly string[];

    /** Adds the text of the error. */
    readonly Log: (error: unknown) => void;
}

/** A list of errors that is empty at first, and what adds one to it. */
export function CollectErrors(): ICollectedErrors {
    const texts: string[] = [];
    return {
        Texts: texts,

        /** Adds the text. */
        Log(error) {
            texts.push(String(error));
        },
    };
}