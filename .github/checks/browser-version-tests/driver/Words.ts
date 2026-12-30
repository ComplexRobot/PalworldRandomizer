import { readFileSync } from "node:fs";
import Path from "node:path";
import { type Texts, TextWith } from "../../../../PalworldRandomizer.DomRenderer/UI/Texts/Texts.ts";
import { LoadPackage } from "../../host-questions/LoadPackage.ts";

/** The file of the English texts, in which the app speaks at a first visit. */
const _file = Path.resolve(import.meta.dirname, "../../../../PalworldRandomizer.Core/Metadata/Locales/en.yml");

/** Whether the value holds texts by their names. */
function IsTexts(value: unknown): value is Texts {
    return typeof value === "object" && value !== null
        && Object.values(value).every(text => typeof text === "string");
}

/** Reads the texts. */
function ReadTexts(): Texts {
    const texts: unknown = LoadPackage("yaml").parse(readFileSync(_file, "utf8"));

    if (!IsTexts(texts)) {
        throw new TypeError(`${_file} holds something other than texts.`);
    }

    return texts;
}

/** The English texts of the app. */
const _texts = ReadTexts();

/** The English text of the app with the name, with the value in its gap. */
export function Words(name: string, value = "{0}"): string {
    return TextWith(_texts, name, value);
}