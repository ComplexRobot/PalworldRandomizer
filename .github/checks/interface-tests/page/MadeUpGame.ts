import type { IGameArea } from "../../../../PalworldRandomizer.DomRenderer/UI/Host/IGameArea.js";
import type { IGameCharacter } from "../../../../PalworldRandomizer.DomRenderer/UI/Host/IGameCharacter.js";
import type { IGameLists } from "../../../../PalworldRandomizer.DomRenderer/UI/Host/IGameLists.js";
import type { IGameWords } from "../../../../PalworldRandomizer.DomRenderer/UI/Host/IGameWords.js";
import { LargeFilteredGame } from "../../../../PalworldRandomizer.DomRenderer/UI/Randomizer/TestFilteredGame.ts";
import { LamballArea } from "../../../../PalworldRandomizer.DomRenderer/UI/Randomizer/TestGameLists.ts";
import type { MadeUpSystem } from "../../made-up-host/MadeUpSystem.ts";

/** The number of rarities in the large game. */
const _rarities = 10;

/** A picture of 4 by 4 pixels as a PNG file. */
const _picture = "iVBORw0KGgoAAAANSUhEUgAAAAQAAAAECAIAAAAmkwkpAAAAEUlEQVR4nGMwmHABjhiI4wAAgFIZAY7zFHMAAAAASUVORK5CYII=";

/** The character of the symbol, the group and the English name, with the changes. */
function CharacterOf(symbol: string, group: string, name: string,
    changes: Partial<IGameCharacter> = {}): IGameCharacter {
    return {
        Symbol: symbol, Group: group, IsBoss: false, Kind: null, Icon: `PalIcon/${symbol}.png`, Elements: ["Normal"],
        IsNocturnal: false, Rarity: 1, WorkKinds: [], IsInPalpedia: true,
        Names: new Map([["en", name], ["de", `[${name}]`]]), ...changes,
    };
}

/** The first Pal of the Palpedia. */
const _lamball = CharacterOf("SheepBall", "SpawnPals", "Lamball");

/** A Pal that can work. */
const _cattiva = CharacterOf("PinkCat", "SpawnPals", "Cattiva", { Rarity: 3, WorkKinds: ["Mining"] });

/** A Pal of fire. */
const _foxparks = CharacterOf("Kitsunebi", "SpawnPals", "Foxparks", { Elements: ["Fire"], Rarity: 5 });

/** A rare Pal of the night with two elements. */
const _nox = CharacterOf("NightFox", "SpawnPals", "Nox",
    { IsNocturnal: true, Rarity: 9, Elements: ["Fire", "Leaf"], WorkKinds: ["Mining", "Watering"] });

/** An alpha with the name of its Pal. */
const _alpha = CharacterOf("BOSS_NightFox", "SpawnAlphas", "Nox",
    { IsBoss: true, IsNocturnal: true, Rarity: 9, Elements: ["Fire", "Leaf"] });

/** The words of the game, each changed by the function. */
function WordsWith(change: (word: string) => string): IGameWords {
    return {
        Alpha: change("Alpha"), Predator: change("Rampaging"), HumanBoss: change("Wanted"), TowerBoss: change("Tower"),
        Element: change("Element"), WorkSuitability: change("Work"), Level: change("Level"),
        PalpediaNumber: change("Paldeck No."),
        Elements: new Map([["Normal", change("Neutral")], ["Fire", change("Fire")], ["Leaf", change("Grass")]]),
        WorkKinds: new Map([["Mining", change("Mining")], ["Watering", change("Watering")]]),
    };
}

/** The area of the key and the group with its levels and characters. */
function AreaWith(key: string, name: string, levels: IGameArea["Levels"], characters: readonly IGameCharacter[],
    group = "RandomizeField"): IGameArea {
    return { Key: key, Name: name, Group: group, Levels: levels, Characters: characters };
}

/**
 * A small game with Pals, a human, alphas, a predator and a tower boss, but no human boss. The icon of Foxparks is
 * missing, and the human has none.
 */
const _smallGame: IGameLists = {
    Areas: [
        AreaWith("grass_1", "1_1_grass_begin", [[3, 8]], [_lamball, _cattiva]),
        AreaWith("snow_1", "7_1_snow_night", [[45, 52]], [_foxparks, _nox]),
        AreaWith("cage_1", "Cage_Forest", [[12, 14]], [_cattiva], "RandomizeCages"),
        AreaWith(LamballArea, "green_A_SheepBall", [[1, 2]], [_lamball]),
    ],
    Characters: [
        _lamball, _cattiva, _foxparks, _nox,
        CharacterOf("BOSS_SheepBall", "SpawnAlphas", "Lamball", { IsBoss: true, Rarity: 2 }), _alpha,
        { ..._alpha, Symbol: "PREDATOR_NightFox", Group: "SpawnPredators", Kind: "Predator",
            Names: new Map([["en", "Nox with a name of several lines"], ["de", "[Nox]"]]) },
        { ..._alpha, Symbol: "GYM_SheepBall", Group: "SpawnTowerBosses", Kind: "TowerBoss" },
        CharacterOf("Unknown_Symbol", "SpawnAdditionalSymbols", "", { Names: new Map([["en", null], ["de", null]]) }),
        CharacterOf("Hunter_Rifle", "SpawnHumans", "\u0130syan\u202FGunner",
            { Icon: null, Elements: [], IsInPalpedia: false }),
    ],
    ElementTypes: ["Normal", "Fire", "Leaf"].map(name => ({ Name: name, Icon: `Elements/${name}.png` })),
    WorkKinds: ["Mining", "Watering"].map(name => ({ Name: name, Icon: `Work/${name}.png` })),
    AlphaIcon: "Marks/Alpha.png",
    NightIcon: "Marks/Night.png",
    Words: new Map([["en", WordsWith(word => word)], ["de", WordsWith(word => `[${word}]`)]]),
};

/** The name of the icon that every character of the large game has. */
const _sharedIcon = "PalIcon/SheepBall.png";

/** The groups for which no question asks .NET. Their members in the large game go to those of _largeGroups in turn. */
const _otherGroups: readonly string[] = ["SpawnRaidBosses", "SpawnSpecial", "SpawnTerraria", "SpawnTerrariaBosses",
    "SpawnGuards", "SpawnPolice", "SpawnPolicePals", "SpawnTraders", "SpawnPalTraders", "SpawnUselessHumans",
    "SpawnVillagers"];

/** The groups that get as many members as the largest groups of the real game. */
const _largeGroups = ["SpawnHumans", "SpawnAlphas", "SpawnPredators"] as const;

/** The groups of areas for which no question asks .NET. Their areas in the large game go to the dungeons. */
const _otherAreas: readonly string[] = ["RandomizeDungeonBosses", "RandomizeAllArea"];

/**
 * A made-up game with as many areas and characters as the real one. Each character has an icon, and all else is that of
 * the small game.
 */
function LargeGame(): IGameLists {
    const { Areas: areas, Characters: characters } = LargeFilteredGame();
    return {
        ..._smallGame,
        Areas: areas.map(area =>
            _otherAreas.includes(area.Group) ? { ...area, Group: "RandomizeDungeons" } : area),
        Characters: characters.map((character, place) => {
            const name = character.Names.get("en") ?? null;
            const large = _largeGroups[place % _largeGroups.length] ?? "SpawnHumans";
            return {
                ...character, Group: _otherGroups.includes(character.Group) ? large : character.Group,
                Icon: _sharedIcon, Rarity: place % _rarities + 1,
                Names: new Map([["en", name], ["de", `[${String(name)}]`]]),
            };
        }),
    };
}

/** The name of the icon as .NET gives it on the system: with a backslash on Windows. */
function IconOn(system: MadeUpSystem, icon: string | null): string | null {
    return system === "Windows" ? icon?.replaceAll("/", "\\") ?? null : icon;
}

/** The value with the name of its icon as .NET gives it on the system. */
function WithIconOn<Value extends { readonly Icon: string | null }>(system: MadeUpSystem, value: Value): Value {
    return { ...value, Icon: IconOn(system, value.Icon) };
}

/** The small game or the large one, as .NET gives it on the system. */
export function GameOf(size: "Small" | "Large", system: MadeUpSystem): IGameLists {
    const game = size === "Small" ? _smallGame : LargeGame();
    return {
        ...game, Characters: game.Characters.map(character => WithIconOn(system, character)),
        Areas: game.Areas.map(area => ({
            ...area, Characters: area.Characters.map(character => WithIconOn(system, character)),
        })),
        ElementTypes: game.ElementTypes.map(type => WithIconOn(system, type)),
        WorkKinds: game.WorkKinds.map(kind => WithIconOn(system, kind)), AlphaIcon: IconOn(system, game.AlphaIcon),
        NightIcon: IconOn(system, game.NightIcon),
    };
}

/** The icons that .NET saves for the made-up game on the system, by their names. That of Foxparks is missing. */
export function MadeUpIcons(system: MadeUpSystem): Readonly<Record<string, Blob>> {
    const picture = new Blob([Uint8Array.from(atob(_picture), letter => letter.charCodeAt(0))], { type: "image/png" });
    const { Characters: characters, ElementTypes: elements, WorkKinds: works, AlphaIcon: alpha, NightIcon: night } =
        GameOf("Small", system);
    const names = [...characters.filter(character => character.Symbol !== _foxparks.Symbol), ...elements, ...works]
        .map(member => member.Icon);
    return Object.fromEntries([...names, alpha, night].filter(name => name !== null).map(name => [name, picture]));
}