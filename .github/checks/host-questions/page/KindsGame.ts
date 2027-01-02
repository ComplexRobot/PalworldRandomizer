import type { CharacterKind } from "../../../../PalworldRandomizer.DomRenderer/UI/Host/CharacterKind.js";
import type { IGameArea } from "../../../../PalworldRandomizer.DomRenderer/UI/Host/IGameArea.js";
import type { IGameCharacter } from "../../../../PalworldRandomizer.DomRenderer/UI/Host/IGameCharacter.js";
import type { IGameLists } from "../../../../PalworldRandomizer.DomRenderer/UI/Host/IGameLists.js";
import type { MadeUpSystem } from "../../made-up-host/MadeUpSystem.ts";
import { IconPath, NamesAt, QuestionGame } from "./QuestionGame.ts";

/** The symbol of the Pal whose icon the archive holds. Its forms have that icon too. */
const _pal = "MadeUpPal";

/** The bosses of the archive: the symbol, the group and the kind of each. */
const _bosses: readonly (readonly [string, string, CharacterKind | null])[] = [
    ["BOSS_KingWhale", "SpawnAlphas", null],
    ["BOSS_MadeUpHuman", "SpawnHumanBosses", "HumanBoss"],
    ["BOSS_MadeUpNightPal", "SpawnAlphas", null],
    ["BOSS_MadeUpPal", "SpawnAlphas", null],
    ["GYM_MadeUpPal", "SpawnTowerBosses", "TowerBoss"],
];

/** The other humans of the archive, with the group of each. */
const _humans: readonly (readonly [string, string])[] = [
    ["Hunter_Bat", "SpawnHumans"], ["MadeUpHuman", "SpawnAdditionalSymbols"], ["MadeUpTowerBoss", "SpawnTowerHumans"],
];

/** The areas of the archive: the key, the short name, the group, the levels and the symbols of the characters. */
const _areas: readonly (readonly [string, string, string, IGameArea["Levels"], readonly string[]])[] = [
    ["Cage:MadeUpField", "Cage:MadeUpField", "RandomizeCages", [[3, 4]], [_pal, "MadeUpNightPal"]],
    ["BP_PalSpawner_Sheets_dungeon.uasset", "dungeon", "RandomizeDungeons", [[5, 7]], [_pal, "MadeUpNightPal"]],
    [
        "BP_PalSpawner_Sheets_green_A.uasset", "green_A", "RandomizeField", [[5, 7]],
        [_pal, "MadeUpNightPal", "MadeUpHuman"],
    ],
    [
        "BP_PalSpawner_Sheets_MadeUpBoss.uasset", "MadeUpBoss", "RandomizeFieldBosses", [[5, 7]],
        [_pal, "MadeUpNightPal"],
    ],
    ["bp_palmapobjectspawner_palegg_madeup.uasset", "palegg_madeup", "RandomizeEggs", [], [_pal, "MadeUpNightPal"]],
    [
        "BP_PalSpawner_Sheets_plain.uasset", "plain", "RandomizeField", [[5, 7]],
        ["MadeUpPlainPal", "MadeUpTowerBoss"],
    ],
    ["BP_PalSpawner_Sheets_z_F.uasset", "z_F", "RandomizeFieldBosses", [[5, 7], [9, 11]], [_pal, "BOSS_MadeUpPal"]],
];

/** The characters of the archive. The one that is active at night has a form that is too. */
function Characters(system: MadeUpSystem): readonly IGameCharacter[] {
    /** A character with no more than its symbol and its group, whose name no language has. */
    function Plain(symbol: string, group: string): IGameCharacter {
        const isNocturnal = symbol.includes("Night");
        return {
            Symbol: symbol, Group: group, IsBoss: false, Kind: null, Elements: [], IsNocturnal: isNocturnal, Rarity: 1,
            Icon: symbol.endsWith(_pal) ? IconPath(system, "PalIcon", "T_MadeUpPal.png") : null,
            WorkKinds: isNocturnal ? ["Watering"] : [], IsInPalpedia: group === "SpawnPals", Names: NamesAt(null),
        };
    }

    const human = { Rarity: 0, Icon: IconPath(system, "PalIcon", "Human", "T_CommonHuman_icon_normal.png") };
    return [
        { ...Plain(_pal, "SpawnPals"), Names: NamesAt(0) },
        Plain("MadeUpNightPal", "SpawnPals"),
        { ...Plain("MadeUpPlainPal", "SpawnPals"), Elements: ["Leaf"], Rarity: 2 },
        Plain("KingWhale", "SpawnPals"),
        ..._bosses.map(([symbol, group, kind]) =>
            ({ ...Plain(symbol, group), ...kind === "HumanBoss" ? human : {}, IsBoss: true, Kind: kind })),
        ..._humans.map(([symbol, group]) => ({ ...Plain(symbol, group), ...human })),
        { ...Plain("PREDATOR_MadeUpPal", "SpawnPredators"), IsBoss: true, Kind: "Predator" },
    ];
}

/** What .NET loads from the archive with every kind of character, whose words and values are those of the small one. */
export function KindsGame(system: MadeUpSystem): IGameLists {
    const characters = Characters(system);
    return {
        ...QuestionGame(system), Characters: characters,
        Areas: _areas.map(([key, name, group, levels, symbols]) => ({
            Key: key, Name: name, Group: group, Levels: levels,
            Characters: characters.filter(character => symbols.includes(character.Symbol)),
        })),
    };
}