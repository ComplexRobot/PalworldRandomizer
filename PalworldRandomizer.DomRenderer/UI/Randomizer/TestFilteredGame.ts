import type { IGameArea } from "../Host/IGameArea.js";
import type { IGameCharacter } from "../Host/IGameCharacter.js";
import type { IGameLists } from "../Host/IGameLists.js";
import type { IGameWords } from "../Host/IGameWords.js";
import { LamballArea, LargeGame } from "./TestGameLists.ts";
import { AreaCharacters } from "./TestGameSize.ts";

/** What stands before the name of an area in its key, for all areas but that of Lamball At Start. */
const _keyPrefix = "Key of ";

/** How many characters of the large game come to one boss. */
const _bossShare = 3;

/** The number of rarities in the large game. */
const _rarityCount = 11;

/** The step from the number in the name of a character of the large game to that in the next name. */
const _nameStep = 7;

/** The number of numbers in the names of the large game, after which they repeat. */
const _nameCount = 1000;

/** The number of lowest levels that the areas of the large game have. */
const _lowestLevels = 60;

/** How far the highest level of an area in the large game is above its lowest one. */
const _levelSpan = 9;

/** The names of a character in English and in Spanish, in which ñ is a letter of its own after n. */
function NamesOf(english: string | null, spanish: string | null): IGameCharacter["Names"] {
    return new Map([["en", english], ["es-ES", spanish]]);
}

/** A character that no filter but that for the rarity finds, with the changes. */
function CharacterWith(changes: Pick<IGameCharacter, "Symbol" | "Group"> & Partial<IGameCharacter>): IGameCharacter {
    return {
        IsBoss: false, Kind: null, Icon: null, Elements: [], IsNocturnal: false, Rarity: 1, WorkKinds: [],
        IsInPalpedia: false, Names: NamesOf(null, null), ...changes,
    };
}

/** The Pal of the first place in the Palpedia. */
const _palC: IGameCharacter = CharacterWith({
    Symbol: "PalC", Group: "SpawnPals", Elements: ["Fire"], IsNocturnal: true, Rarity: 3, WorkKinds: ["Mining"],
    IsInPalpedia: true, Names: NamesOf("Zebra", "\u00D1and\u00FA"),
});

/** The Pal of the next place. */
const _palA: IGameCharacter = CharacterWith({
    Symbol: "PalA", Group: "SpawnPals", Elements: ["Leaf", "Fire"], WorkKinds: ["Watering", "Mining"],
    IsInPalpedia: true, Names: NamesOf("apple", "Nube"),
});

/** A human without a place and without a name. */
const _humanA: IGameCharacter = CharacterWith({ Symbol: "HumanA", Group: "SpawnHumans" });

/** A human with a kind of work that the game has no word for. */
const _human9: IGameCharacter = CharacterWith({
    Symbol: "HumanB9", Group: "SpawnHumans", WorkKinds: ["Haunting"], Names: NamesOf("Mia", "Mia"),
});

/** Every character in the order of .NET, of which the first three have a place in the Palpedia. */
const _characters: readonly IGameCharacter[] = [
    _palC,
    { ..._palC, Symbol: "BOSS_PalC", Group: "SpawnAlphas", IsBoss: true },
    _palA,
    _humanA,
    _human9,
    { ..._human9, Symbol: "HumanB10", Elements: ["Ghost"], Rarity: 20, WorkKinds: [] },
];

/** The area of the key with the levels and the characters. */
function AreaOf(key: string, group: string, levels: IGameArea["Levels"],
    characters: readonly IGameCharacter[]): IGameArea {
    return { Key: `${_keyPrefix}${key}`, Name: key, Group: group, Levels: levels, Characters: characters };
}

/** The name of the member of FilteredGame, without what stands before it in the key of an area. */
export function WithoutKeyPrefix(name: string): string {
    return name.replace(_keyPrefix, "");
}

/** The words of the game in English, which has none for one of the kinds of work. */
const _words: IGameWords = {
    Alpha: "Alpha Pal", Predator: null, HumanBoss: null, TowerBoss: null, Element: "Element type",
    WorkSuitability: "Work", Level: "By level", PalpediaNumber: null,
    Elements: new Map([["Fire", "Fire"], ["Leaf", "Grass"], ["Dragon", "Dragon"]]),
    WorkKinds: new Map([["Watering", "Watering"], ["Mining", null]]),
};

/**
 * A made-up game with values for each filter and each order. No member has the type Dragon, and the game tells nothing
 * about the type Ghost and the kind of work Haunting.
 */
export const FilteredGame: IGameLists = {
    Areas: [
        AreaOf("Cage", "RandomizeCages", [[18, 21]], [_human9]),
        AreaOf("Egg", "RandomizeEggs", [], [_palA]),
        AreaOf("Field 9", "RandomizeField", [[5, 9]], [_palA]),
        AreaOf("Field 10", "RandomizeField", [[5, 12]], [_palC, _humanA]),
        { ...AreaOf("Meadow", "RandomizeField", [[1, 3]], []), Key: LamballArea },
    ],
    Characters: _characters,
    ElementTypes: [
        { Name: "Fire", Icon: "Fire.png" }, { Name: "Leaf", Icon: null }, { Name: "Dragon", Icon: "Dragon.png" },
    ],
    WorkKinds: [{ Name: "Watering", Icon: "Watering.png" }, { Name: "Mining", Icon: null }],
    AlphaIcon: "Alpha.png",
    NightIcon: "Night.png",
    Words: new Map([["en", _words]]),
};

/**
 * A made-up game as large as the real one, in which every character has a name of its own, element types and kinds of
 * work.
 */
export function LargeFilteredGame(): IGameLists {
    const { Areas: areas, Characters: characters } = LargeGame();
    const named = characters.map((character, index) => ({
        ..._palA, Symbol: character.Symbol, Group: character.Group, IsBoss: index % _bossShare === 0,
        Rarity: index % _rarityCount,
        Names: NamesOf(`Name ${String((index * _nameStep) % _nameCount)} of ${character.Symbol}`, null),
    }));
    return {
        ...FilteredGame,
        Areas: areas.map((area, index) => ({
            ...area, Levels: [[index % _lowestLevels, (index % _lowestLevels) + _levelSpan]],
            Characters: named.slice(index, index + AreaCharacters),
        })),
        Characters: named,
    };
}