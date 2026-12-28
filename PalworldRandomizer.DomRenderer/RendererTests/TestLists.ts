import type { IGameLists } from "../UI/Host/IGameLists.js";

/** The name of the icon of the Pal and its boss form, as .NET on Windows saves it. */
const _palIcon = String.raw`PalIcon\T_PalA.png`;

/**
 * The lists of a small game as .NET writes them into its message. The Pal and its boss form share their names. The
 * human has no icon and no name in Japanese.
 */
export function SentLists(): Readonly<Record<string, unknown>> {
    return {
        Areas: [
            { Key: "Cage:A", Name: "Cage:A", Group: "RandomizeCages" },
            { Key: "BP_PalSpawner_Sheets_green_A.uasset", Name: "green_A", Group: "RandomizeField" },
        ],
        Characters: [
            { Symbol: "PalA", Group: "SpawnPals", IsBoss: false, Icon: _palIcon },
            { Symbol: "BOSS_PalA", Group: "SpawnAlphas", IsBoss: true, Icon: _palIcon },
            { Symbol: "HumanA", Group: "SpawnHumans", IsBoss: false, Icon: null },
        ],
        Texts: ["Pal A", "Human A", "パルA"],
        Names: Object.fromEntries([["en", [0, 0, 1]], ["ja", [2, 2, null]]]),
    };
}

/** The same lists as the page reads them. */
export function ReadLists(): IGameLists {
    const names = new Map([["en", "Pal A"], ["ja", "パルA"]]);
    return {
        Areas: [
            { Key: "Cage:A", Name: "Cage:A", Group: "RandomizeCages" },
            { Key: "BP_PalSpawner_Sheets_green_A.uasset", Name: "green_A", Group: "RandomizeField" },
        ],
        Characters: [
            { Symbol: "PalA", Group: "SpawnPals", IsBoss: false, Icon: _palIcon, Names: names },
            { Symbol: "BOSS_PalA", Group: "SpawnAlphas", IsBoss: true, Icon: _palIcon, Names: names },
            {
                Symbol: "HumanA", Group: "SpawnHumans", IsBoss: false, Icon: null,
                Names: new Map([["en", "Human A"], ["ja", null]]),
            },
        ],
    };
}