import type { IGameArea } from "../UI/Host/IGameArea.js";
import type { IGameCharacter } from "../UI/Host/IGameCharacter.js";
import type { IGameLists } from "../UI/Host/IGameLists.js";
import type { IGameWords } from "../UI/Host/IGameWords.js";

/** The name of the icon of the Pal and its boss form, as .NET on Windows saves it. */
const _palIcon = String.raw`PalIcon\T_PalA.png`;

/** The name of the symbol for an alpha. */
const _alphaIcon = String.raw`Symbol\T_Alpha.png`;

/** The name of the symbol for the night. */
const _nightIcon = String.raw`Symbol\T_Night.png`;

/** The element types of the small game, of which the second has no picture. */
const _elementTypes: IGameLists["ElementTypes"] = [{ Name: "Fire", Icon: "Fire.png" }, { Name: "Leaf", Icon: null }];

/** The kinds of work suitability of the small game, of which the second has no picture. */
const _workKinds: IGameLists["WorkKinds"] = [
    { Name: "EmitFlame", Icon: "Flame.png" }, { Name: "Watering", Icon: null },
    { Name: "MonsterFarm", Icon: "Farm.png" },
];

/** The words of the small game in English, without those of the element types and the kinds of work suitability. */
const _headings: Readonly<Omit<IGameWords, "Elements" | "WorkKinds">> = {
    Alpha: "Alpha", Predator: "Predator", HumanBoss: "Human", TowerBoss: "Tower", Element: "Element",
    WorkSuitability: "Work", Level: null, PalpediaNumber: "Number",
};

/** The area with both forms of the Pal, without its characters. */
const _area: Readonly<Omit<IGameArea, "Characters">> = {
    Key: "BP_PalSpawner_Sheets_green_A.uasset", Name: "green_A", Group: "RandomizeField", Levels: [[3, 8], [12, 12]],
};

/** The Pal without its names as .NET writes it, with two element types and the first and the third kind of work. */
export const SentPal: Readonly<Record<string, unknown>> = {
    Symbol: "PalA", Group: "SpawnPals", IsBoss: false, Kind: null, Icon: _palIcon, Elements: [1, 0], IsNocturnal: true,
    Rarity: 5, Work: 5, IsInPalpedia: true, Names: 0,
};

/** An area with both forms of the Pal, as .NET writes it. */
export const SentArea: Readonly<Record<string, unknown>> = { ..._area, Characters: [0, 1] };

/** The words of a language, as .NET writes them. */
export const SentWords: Readonly<Record<string, unknown>> = {
    ..._headings, Elements: ["Fire", null], WorkKinds: ["Kindling", "Watering", "Farming"],
};

/**
 * The lists of a small game as .NET writes them into its message. The Pal and its boss form share their names. The
 * human has no icon, no name in Japanese, no element type and no kind of work, and the eggs have no level.
 */
export function SentLists(): Readonly<Record<string, unknown>> {
    return {
        Areas: [
            { ...SentArea, Key: "Egg:A", Name: "Egg:A", Group: "RandomizeEggs", Levels: [] },
            SentArea,
        ],
        Characters: [
            SentPal,
            { ...SentPal, Symbol: "BOSS_PalA", Group: "SpawnAlphas", IsBoss: true },
            {
                Symbol: "BOSS_HumanA", Group: "SpawnHumanBosses", IsBoss: true, Kind: "HumanBoss", Icon: null,
                Elements: [], IsNocturnal: false, Rarity: 1, Work: 0, IsInPalpedia: false, Names: 1,
            },
        ],
        Texts: ["Pal A", "Human A", "パルA"],
        Languages: ["en", "ja"],
        Names: [[0, 2], [1, null]],
        ElementTypes: _elementTypes,
        WorkKinds: _workKinds,
        AlphaIcon: _alphaIcon,
        NightIcon: _nightIcon,
        Words: Object.fromEntries([["en", SentWords]]),
    };
}

/** The same lists as the page reads them. */
export function ReadLists(): IGameLists {
    const pal: IGameCharacter = {
        Symbol: "PalA", Group: "SpawnPals", IsBoss: false, Kind: null, Icon: _palIcon, Elements: ["Leaf", "Fire"],
        IsNocturnal: true, Rarity: 5, WorkKinds: ["EmitFlame", "MonsterFarm"], IsInPalpedia: true,
        Names: new Map([["en", "Pal A"], ["ja", "パルA"]]),
    };
    const boss: IGameCharacter = { ...pal, Symbol: "BOSS_PalA", Group: "SpawnAlphas", IsBoss: true };
    const area: IGameArea = { ..._area, Characters: [pal, boss] };
    const words: IGameWords = {
        ..._headings, Elements: new Map([["Fire", "Fire"], ["Leaf", null]]),
        WorkKinds: new Map([["EmitFlame", "Kindling"], ["Watering", "Watering"], ["MonsterFarm", "Farming"]]),
    };
    return {
        Areas: [
            { ...area, Key: "Egg:A", Name: "Egg:A", Group: "RandomizeEggs", Levels: [] }, area,
        ],
        Characters: [
            pal, boss,
            {
                Symbol: "BOSS_HumanA", Group: "SpawnHumanBosses", IsBoss: true, Kind: "HumanBoss", Icon: null,
                Elements: [], IsNocturnal: false, Rarity: 1, WorkKinds: [], IsInPalpedia: false,
                Names: new Map([["en", "Human A"], ["ja", null]]),
            },
        ],
        ElementTypes: _elementTypes,
        WorkKinds: _workKinds,
        AlphaIcon: _alphaIcon,
        NightIcon: _nightIcon,
        Words: new Map([["en", words]]),
    };
}