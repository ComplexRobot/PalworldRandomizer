import { readFile } from "node:fs/promises";

/** The line with which the rules for a contrast theme of the system begin in a style sheet. */
const _contrastQuery = "@media (forced-colors: active) {";

/** The text of the style sheet before its rules for a contrast theme of the system, and the text from them on. */
export async function SheetParts(sheet: URL): Promise<readonly [string, string]> {
    const text = await readFile(sheet, "utf8");
    const [usual = "", contrast = ""] = text.split(_contrastQuery);
    return [usual, contrast];
}