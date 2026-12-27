import { FirstDateSettings } from "../Dates/FirstDateSettings.ts";
import { English } from "../Languages/LanguageTexts.ts";
import type { ISettings } from "./ISettings.ts";

/** The settings of a first start. */
export const FirstSettings: ISettings = { Language: English, GameVersion: "", ...FirstDateSettings };