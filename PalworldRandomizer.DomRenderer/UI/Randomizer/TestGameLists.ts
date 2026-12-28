import type { IGameArea } from "../Host/IGameArea.js";
import type { IGameCharacter } from "../Host/IGameCharacter.js";
import type { IGameLists } from "../Host/IGameLists.js";
import type { MemberKind } from "./MemberKind.ts";
import { RandomizerSettings } from "./RandomizerSettings.ts";

/** The key of the area that Lamball At Start leaves as it is in the game. */
export const LamballArea = "BP_PalSpawner_Sheets_green_A_SheepBall.uasset";

/** The area of the key and the group, whose short name is its key. */
function AreaOf(key: string, group: string): IGameArea {
    return { Key: key, Name: key, Group: group };
}

/** The character of the symbol and the group, which is no boss and has a name in English and none in German. */
function CharacterOf(symbol: string, group: string): IGameCharacter {
    return {
        Symbol: symbol, Group: group, IsBoss: false, Icon: `PalIcon/${symbol}.png`,
        Names: new Map([["en", `Name of ${symbol}`], ["de", null]]),
    };
}

/** The lists of a made-up game, in which most groups have no member. */
export const SmallGame: IGameLists = {
    Areas: [
        AreaOf(LamballArea, "RandomizeField"),
        AreaOf("FieldA", "RandomizeField"),
        AreaOf("FieldB", "RandomizeField"),
        AreaOf("Cage:A", "RandomizeCages"),
        AreaOf("Cage:B", "RandomizeCages"),
    ],
    Characters: [
        CharacterOf("PalA", "SpawnPals"),
        CharacterOf("PalB", "SpawnPals"),
        CharacterOf("AlphaA", "SpawnAlphas"),
        CharacterOf("OtherA", "SpawnAdditionalSymbols"),
        CharacterOf("OtherB", "SpawnAdditionalSymbols"),
    ],
};

/** The number of areas of the real game. */
const _areaCount = 400;

/** The number of characters of the real game. */
const _characterCount = 1186;

/** The number of made-up names, each with its group. They go around all groups of the kind. */
function NamesOf(kind: MemberKind, count: number): readonly (readonly [string, string])[] {
    const groups = RandomizerSettings.filter(setting => setting.MemberKind === kind).map(setting => setting.Name);
    const rounds = Array.from({ length: Math.ceil(count / groups.length) }, () => groups).flat();
    return rounds.slice(0, count).map((group, place) => [`Made-up ${kind} ${String(place)}`, group] as const);
}

/** The lists of a made-up game with as many areas and characters as the real one. */
export function LargeGame(): IGameLists {
    return {
        Areas: NamesOf("areas", _areaCount).map(([key, group]) => AreaOf(key, group)),
        Characters: NamesOf("characters", _characterCount).map(([symbol, group]) => CharacterOf(symbol, group)),
    };
}