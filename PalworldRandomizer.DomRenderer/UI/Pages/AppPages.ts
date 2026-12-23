/** The pages of the app, in the order in which the New Tab page offers them. */
export const AppPages = ["RandomizerSettings", "RandomizerGenerate", "SpawnEditor", "Settings"] as const;

/** A page of the app that the New Tab page offers. */
export type AppPage = (typeof AppPages)[number];