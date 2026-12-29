import { NewSettingsLayout } from "../Settings/SettingsLayout.ts";
import type { ITabLayout } from "./ITabLayout.ts";
import { ScrollPlaces } from "./ScrollPlaces.ts";

/** The layout of a new tab, in which the user has changed nothing. */
export function NewTabLayout(): ITabLayout {
    return { Scroll: new ScrollPlaces(), Settings: NewSettingsLayout() };
}