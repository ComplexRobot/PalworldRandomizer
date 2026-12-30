/** Whether the entry of the error log holds all of the texts. */
export function HoldsAll(entry: string, texts: readonly string[]): boolean {
    return texts.every(text => entry.includes(text));
}