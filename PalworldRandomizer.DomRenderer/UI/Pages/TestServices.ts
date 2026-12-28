import { NoIcons } from "../Icons/TestIconFiles.ts";
import { NewLicenses } from "../Licenses/TestLicenses.ts";
import { NewRandomizer } from "../Randomizer/TestRandomizerStore.ts";
import { LanguagesOf, NewSettings } from "../Settings/TestSettings.ts";
import type { IPageServices } from "./IPageServices.ts";

/**
 * What the pages of the tests act on, in English and without game files. The changes take the place of its own members.
 */
export function NewServices(changes: Partial<IPageServices> = {}): IPageServices {
    return {
        Licenses: NewLicenses(),
        Settings: NewSettings("en"),
        Randomizer: NewRandomizer(),
        Languages: LanguagesOf("en", "fr", "de"),
        GameFiles: null,
        Icons: NoIcons(),
        DotNet: null,
        ...changes,
    };
}