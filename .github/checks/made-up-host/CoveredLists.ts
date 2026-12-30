import { EverySystem, type MadeUpSystem } from "./MadeUpSystem.ts";

/** What tells the lists, as the guard names it. */
const _start = "GameData.Load lists ";

/** The contents of the lists that the questions got from .NET on every system, as ListKinds names them. */
const _contents: readonly string[] = [
    "a character with Elements none",
    "a character with Elements one",
    "a character with Elements several",
    "a character with Group SpawnAdditionalSymbols",
    "a character with Group SpawnAlphas",
    "a character with Group SpawnHumanBosses",
    "a character with Group SpawnHumans",
    "a character with Group SpawnPals",
    "a character with Group SpawnPredators",
    "a character with Group SpawnTowerBosses",
    "a character with Group SpawnTowerHumans",
    "a character with Icon null",
    "a character with IsBoss false",
    "a character with IsBoss true",
    "a character with IsInPalpedia false",
    "a character with IsInPalpedia true",
    "a character with IsNocturnal false",
    "a character with IsNocturnal true",
    "a character with Kind HumanBoss",
    "a character with Kind Predator",
    "a character with Kind TowerBoss",
    "a character with Kind null",
    "a character with Names in every language",
    "a character with Names in no language",
    "a character with Names in some languages",
    "a character with Rarity 0",
    "a character with Rarity above 0",
    "a character with WorkKinds none",
    "a character with WorkKinds one",
    "a character with WorkKinds several",
    "an area with Characters one",
    "an area with Characters several",
    "an area with Group RandomizeCages",
    "an area with Group RandomizeDungeons",
    "an area with Group RandomizeEggs",
    "an area with Group RandomizeField",
    "an area with Group RandomizeFieldBosses",
    "an area with Group RandomizeSingleSpawns",
    "an area with Levels none",
    "an area with Levels one",
    "an area with Levels several",
    "an element type with Icon null",
    "the word Alpha as a text",
    "the word Element as a text",
    "the word HumanBoss as a text",
    "the word Level as a text",
    "the word Level as null",
    "the word PalpediaNumber as a text",
    "the word Predator as a text",
    "the word TowerBoss as a text",
    "the word WorkSuitability as a text",
    "the word of a kind of work as a text",
    "the word of an element type as a text",
    "the word of an element type as null",
];

/** The icons that the lists name. */
const _icons: readonly string[] = [
    "AlphaIcon",
    "NightIcon",
    "a character with Icon",
    "a kind of work with Icon",
    "an element type with Icon",
];

/** The systems by the separator in the name of an icon. */
const _separators: Readonly<Record<string, readonly MadeUpSystem[]>> =
    { "\\": ["Windows"], "/": EverySystem.filter(system => system !== "Windows") };

/** Each kind of content that the questions got in the lists of a real .NET, with the systems on which they got it. */
export const CoveredLists: Readonly<Record<string, readonly MadeUpSystem[]>> = Object.fromEntries([
    ..._contents.map(kind => [`${_start}${kind}`, EverySystem] as const),
    ..._icons.flatMap(icon => Object.entries(_separators).map(([separator, systems]) =>
        [`${_start}${icon} a name with ${separator}`, systems] as const)),
]);