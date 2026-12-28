import type { IGameLists } from "../Host/IGameLists.js";
import type { MemberKind } from "./MemberKind.ts";
import { RandomizerSettings } from "./RandomizerSettings.ts";

/** The key of the area that Lamball At Start leaves as it is in the game. */
export const LamballArea = "BP_PalSpawner_Sheets_green_A_SheepBall.uasset";

/** The lists of a made-up game, in which most groups have no member. */
export const SmallGame: IGameLists = {
    Areas: [
        { Key: LamballArea, Group: "RandomizeField" },
        { Key: "FieldA", Group: "RandomizeField" },
        { Key: "FieldB", Group: "RandomizeField" },
        { Key: "Cage:A", Group: "RandomizeCages" },
        { Key: "Cage:B", Group: "RandomizeCages" },
    ],
    Characters: [
        { Symbol: "PalA", Group: "SpawnPals" },
        { Symbol: "PalB", Group: "SpawnPals" },
        { Symbol: "AlphaA", Group: "SpawnAlphas" },
        { Symbol: "OtherA", Group: "SpawnAdditionalSymbols" },
        { Symbol: "OtherB", Group: "SpawnAdditionalSymbols" },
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
        Areas: NamesOf("areas", _areaCount).map(([name, group]) => ({ Key: name, Group: group })),
        Characters: NamesOf("characters", _characterCount).map(([name, group]) => ({ Symbol: name, Group: group })),
    };
}