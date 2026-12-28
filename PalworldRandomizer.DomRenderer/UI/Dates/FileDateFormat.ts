import type { LocalizedText } from "../Texts/LocalizedText.ts";
import { TextOf, TextWith } from "../Texts/Texts.ts";
import { FormattedDate } from "./FormattedDate.ts";

/** The date format for the names of generated files until the user chooses another one. */
export const FirstFileDateFormat = "yyyy-MM-dd-HH-mm-ss";

/** The characters that Windows refuses in the name of a file, of which macOS and Linux refuse the slash too. */
const _refusedCharacters = "<>:\"/\\|?*";

/** The character right behind those that Windows refuses because they are invisible, such as a tab. */
const _firstVisibleCharacter = " ";

/**
 * The names that Windows keeps for devices, also with a period and more behind them. It keeps COM1 too, but no format
 * gives that name, because an M always stands for the month or the minute.
 */
const _deviceName = /^(?:CON|PRN|AUX|NUL|LPT[1-9\u00B9\u00B2\u00B3]) *(?:\.|$)/i;

/**
 * The most bytes of a date in a name. The systems take 255 for the whole name, which also holds the number behind the
 * date and the ending of the file.
 */
const _mostBytes = 200;

/** The dates that give each group its least number and its widest one. */
const _tryDates: readonly number[] = [new Date(2001, 0, 1, 1, 1, 1).getTime(),
    new Date(2010, 9, 10, 10, 10, 10).getTime()];

/** What is wrong with the date format for the names of files, or null when every system allows the names it gives. */
export function FileDateFormatFault(format: string): LocalizedText | null {
    if (format.trim() === "") {
        return texts => TextWith(texts, "EmptyFileDateFormatText", FirstFileDateFormat);
    }

    const refused = Array.from(format).find(character => _refusedCharacters.includes(character));

    if (refused !== undefined) {
        return texts => TextWith(texts, "RefusedCharacterText", refused);
    }

    if (Array.from(format).some(character => character < _firstVisibleCharacter)) {
        return texts => TextOf(texts, "InvisibleCharacterText");
    }

    const names = _tryDates.map(time => FormattedDate(format, new Date(time)));

    if (names.some(name => _deviceName.test(name))) {
        return texts => TextOf(texts, "DeviceNameText");
    }

    return names.some(name => new TextEncoder().encode(name).length > _mostBytes)
        ? texts => TextOf(texts, "LongFileDateFormatText") : null;
}