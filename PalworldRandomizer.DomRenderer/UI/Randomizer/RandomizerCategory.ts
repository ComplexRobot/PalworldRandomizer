/** The categories of the page Randomizer Settings, in the order of its list. The page opens with the first one. */
export const RandomizerCategories = [
    "Randomize", "AreaGroupType", "SpawnGroupSettings", "Probability", "PossiblePalSpawns", "LevelAdjustment",
    "IndividualCountMultiplier", "AdditionalSettings",
] as const;

/** A category of the page Randomizer Settings. */
export type RandomizerCategory = (typeof RandomizerCategories)[number];