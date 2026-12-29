import type { IGameLists } from "../Host/IGameLists.js";
import { English } from "../Languages/LanguageTexts.ts";
import { TextOf, type Texts } from "../Texts/Texts.ts";
import type { IRandomizerSetting } from "./IRandomizerSetting.ts";

/** The name of the row whose first setting has the internal name. */
export function RowName(row: string, texts: Texts): string {
    return TextOf(texts, `${row}SettingName`);
}

/** The internal name of the group of the alphas. */
const _alphaGroup = "SpawnAlphas";

/**
 * The name of the group of members in the language of the code. That of the alphas is the word of the loaded game where
 * the game has one of its own for the language, because the texts of the UI can lack the language.
 */
export function MemberGroupName(group: string, texts: Texts, lists: IGameLists | null, code: string): string {
    const [word, englishWord] = [code, English].map(language => lists?.Words.get(language)?.Alpha ?? null);
    return group === _alphaGroup && word !== englishWord ? word ?? RowName(group, texts) : RowName(group, texts);
}

/**
 * The description of the row whose first setting has the internal name. An empty line stands between two paragraphs,
 * and each item of a list has a line of its own that starts with a hyphen.
 */
export function RowDescription(row: string, texts: Texts): string {
    return TextOf(texts, `${row}SettingDescription`);
}

/** What the user has to know before turning the setting of the row on, or null when that is nothing. */
export function RowWarning(row: string, texts: Texts): string | null {
    return texts[`${row}Warning`] ?? null;
}

/** The name of the control of the setting within its row, which is the name of the row when it stands there alone. */
export function ControlName(setting: IRandomizerSetting, texts: Texts): string {
    return setting.Control === null ? RowName(setting.Row, texts) : TextOf(texts, `${setting.Control}ControlName`);
}

/** The name of the group of options, which a screen reader tells. */
export function OptionGroupName(group: string, texts: Texts): string {
    return TextOf(texts, `${group}GroupName`);
}

/** The name that the user sees for the choice of the setting. */
export function ChoiceName(setting: IRandomizerSetting, choice: string, texts: Texts): string {
    return TextOf(texts, `${setting.Name}${choice.replaceAll(/[^A-Za-z0-9]/g, "")}ChoiceName`);
}