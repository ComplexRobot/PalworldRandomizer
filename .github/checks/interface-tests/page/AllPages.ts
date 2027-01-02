/**
 * Every page of the app but the New Tab page, in the order in which that one lists them. The list stands here and does
 * not come from the app, so that a test fails when the app loses a page.
 */
export const AllPages = ["RandomizerSettings", "RandomizerGenerate", "SpawnEditor", "Settings"] as const;