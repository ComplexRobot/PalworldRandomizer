/** The categories of the Settings page, in the order of its list. The page opens with the first one. */
export const SettingsCategories = ["Setup", "Licenses"] as const;

/** A category of the Settings page. */
export type SettingsCategory = (typeof SettingsCategories)[number];