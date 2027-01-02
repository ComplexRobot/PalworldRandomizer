import type { IGameArea } from "../../../../PalworldRandomizer.DomRenderer/UI/Host/IGameArea.js";
import type { IGameCharacter } from "../../../../PalworldRandomizer.DomRenderer/UI/Host/IGameCharacter.js";
import type { IGameLists } from "../../../../PalworldRandomizer.DomRenderer/UI/Host/IGameLists.js";
import type { IGameWords } from "../../../../PalworldRandomizer.DomRenderer/UI/Host/IGameWords.js";
import type { IPicturedValue } from "../../../../PalworldRandomizer.DomRenderer/UI/Host/IPicturedValue.js";
import type { MadeUpSystem } from "../../made-up-host/MadeUpSystem.ts";

/**
 * The element types of the made-up archive, in the order of the game. They and the kinds of work stand in lists of C#,
 * KnownElementTypes.cs and KnownWorkKinds.cs, which no script of the page can read. The question about the lists of the
 * game fails when they differ from these.
 */
const _elements: readonly string[] =
    ["Normal", "Fire", "Water", "Leaf", "Electricity", "Ice", "Earth", "Dark", "Dragon"];

/** An element type of the archive that the app does not know, as a new version of the game can bring one. */
const _newElement = "MadeUpNewElement";

/** The kinds of work suitability of the made-up archive, in the order of the game. */
const _workKinds: readonly string[] = [
    "EmitFlame", "Watering", "Seeding", "GenerateElectricity", "Handcraft", "Collection", "Deforest", "Mining",
    "OilExtraction", "ProductMedicine", "Cool", "Transport", "MonsterFarm",
];

/** The names of the Pal and the human in the languages that the questions look at. The archive has no Dutch ones. */
const _names: Readonly<Record<string, readonly [string | null, string | null]>> = {
    en: ["Made-up Pal", "Made-up Human"],
    de: ["Erfundenes Pal", null],
    nl: ["Made-up Pal", "Made-up Human"],
    ja: ["\u67B6\u7A7A\u306E\u30D1\u30EB", "\u67B6\u7A7A\u306E\u4EBA\u9593"],
};

/** The languages that the questions look at. The archive lacks some texts in the second one, and all in the third. */
export const Languages: readonly string[] = Object.keys(_names);

/** The name of the icon on the system, whose separator .NET puts into it. */
function IconPath(system: MadeUpSystem, ...parts: readonly string[]): string {
    return parts.join(system === "Windows" ? "\\" : "/");
}

/** The name of the icon of the Pal on the system. */
export function PalIcon(system: MadeUpSystem): string {
    return IconPath(system, "PalIcon", "T_MadeUpPal.png");
}

/** The name of the icon on the system that every human has. */
export function HumanIcon(system: MadeUpSystem): string {
    return IconPath(system, "PalIcon", "Human", "T_CommonHuman_icon_normal.png");
}

/** The names of the Pal or the human in the languages, or none in every one for null. */
export function NamesAt(place: 0 | 1 | null): ReadonlyMap<string, string | null> {
    return new Map(Object.entries(_names).map(([language, names]) =>
        [language, place === null ? null : names[place]] as const));
}

/** The characters: a Pal and a human. */
function Characters(system: MadeUpSystem): readonly [IGameCharacter, IGameCharacter] {
    const shared = { IsBoss: false, Kind: null, IsNocturnal: false, Rarity: 0 };
    return [{
        ...shared, Symbol: "MadeUpPal", Group: "SpawnPals", Icon: PalIcon(system),
        Elements: ["Leaf", "Dragon"], WorkKinds: ["Watering", "MonsterFarm"], IsInPalpedia: true, Names: NamesAt(0),
    }, {
        ...shared, Symbol: "MadeUpHuman", Group: "SpawnAdditionalSymbols", Icon: HumanIcon(system),
        Elements: [], WorkKinds: [], IsInPalpedia: false, Names: NamesAt(1),
    }];
}

/** The areas: a cage, an area of the field and an egg. */
function Areas(pal: IGameCharacter, human: IGameCharacter): readonly IGameArea[] {
    return [
        {
            Key: "Cage:MadeUpField", Name: "Cage:MadeUpField", Group: "RandomizeCages", Levels: [[3, 4]],
            Characters: [pal],
        },
        {
            Key: "BP_PalSpawner_Sheets_green_A.uasset", Name: "green_A", Group: "RandomizeSingleSpawns",
            Levels: [[5, 7]], Characters: [pal, human],
        },
        {
            Key: "bp_palmapobjectspawner_palegg_madeup.uasset", Name: "palegg_madeup", Group: "RandomizeEggs",
            Levels: [], Characters: [pal],
        },
    ];
}

/** The word of the name in the language, as the archive has it. */
function WordIn(language: string, name: string): string {
    return `Made-up ${name} in ${language}`;
}

/** The words in the language. The English ones stand in for a language that the archive lacks. */
function Words(language: string): IGameWords {
    const own = language === "nl" ? "en" : language;
    const elements = _elements.map(name => [name, WordIn(own, name)] as const);
    return {
        Alpha: WordIn(own, "Alpha"), Predator: WordIn(own, "Predator"), HumanBoss: WordIn(own, "HumanBoss"),
        TowerBoss: WordIn(own === "de" ? "en" : own, "TowerBoss"), Element: WordIn(own, "Element"),
        WorkSuitability: WordIn(own, "WorkSuitability"), Level: own === "ja" ? WordIn(own, "Level") : null,
        PalpediaNumber: WordIn(own, "PalpediaNumber"),
        Elements: new Map([...elements, [_newElement, null] as const]),
        WorkKinds: new Map(_workKinds.map(name => [name, WordIn(own, name)] as const)),
    };
}

/** The number with the zeros before it that the game has in the names of its pictures. */
function TwoDigits(number: number): string {
    return String(number).padStart(2, "0");
}

/** The symbol of the name. */
function SymbolPath(system: MadeUpSystem, name: string): string {
    return IconPath(system, "Symbol", `${name}.png`);
}

/** What .NET loads from the archive of made_up_game_files.py that the questions use. */
export function QuestionGame(system: MadeUpSystem): IGameLists {
    const [pal, human] = Characters(system);
    const elements: readonly IPicturedValue[] = [
        ..._elements.map((name, place) =>
            ({ Name: name, Icon: SymbolPath(system, `T_Icon_element_s_${TwoDigits(place)}`) })),
        { Name: _newElement, Icon: null },
    ];
    const kinds: readonly IPicturedValue[] = _workKinds.map((name, place) =>
        ({ Name: name, Icon: SymbolPath(system, `T_icon_palwork_${TwoDigits(_workKinds.length - 1 - place)}`) }));
    return {
        Areas: Areas(pal, human), Characters: [pal, human], ElementTypes: elements, WorkKinds: kinds,
        AlphaIcon: SymbolPath(system, "T_icon_enemy_strong"), NightIcon: SymbolPath(system, "T_icon_timezone_night"),
        Words: new Map(Languages.map(language => [language, Words(language)] as const)),
    };
}

/** The name of each icon that the lists tell, that of the first character first. */
export function IconNames(lists: IGameLists): readonly string[] {
    const pictured = [...lists.Characters, ...lists.ElementTypes, ...lists.WorkKinds].map(value => value.Icon);
    return [...new Set([...pictured, lists.AlphaIcon, lists.NightIcon])].filter(name => name !== null);
}

/** The pictures that .NET saves for the characters, the values and the symbols of the archive. */
export function QuestionIcons(system: MadeUpSystem): Readonly<Record<string, Blob>> {
    const picture = new Blob(["a picture"], { type: "image/png" });
    return Object.fromEntries(IconNames(QuestionGame(system)).map(name => [name, picture] as const));
}