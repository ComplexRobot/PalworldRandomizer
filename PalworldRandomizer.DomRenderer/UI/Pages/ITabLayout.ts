import type { SettingsLayout } from "../Settings/SettingsLayout.ts";
import type { ScrollPlaces } from "./ScrollPlaces.ts";

/** What a tab remembers of its pages as long as it is open. */
export interface ITabLayout {
    /** How far the pages, their categories and the elements in them are scrolled. */
    readonly Scroll: ScrollPlaces;

    /** What the user opened, scrolled and switched on the Settings page. */
    readonly Settings: SettingsLayout;
}