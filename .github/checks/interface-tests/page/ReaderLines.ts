import { AllPages } from "./AllPages.ts";
import { RandomizerCategories } from "./SettingRows.ts";
import { GamePaths } from "./TestApp.ts";
import { Words } from "./Texts.ts";

/** A category of the randomizer. */
type RandomizerCategory = (typeof RandomizerCategories)[number];

/** The controls that stand on every page. */
const _frame = ["button NewTabButtonName", "button LanguageButtonName", "button SettingsPageName"] as const;

/** The rarities that have a weight. */
const _rarities = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 20] as const;

/**
 * The controls of each category of the randomizer with their roles. A name is that of a setting, the second one that
 * of its part, and a percent sign ends the name of a control for a share. The role "more" is the button that shows the
 * whole description, and any other name is that of a text.
 */
const _categories: Readonly<Record<RandomizerCategory, string>> = {
    AreaSelections: "searchbox SearchAreasHint|combobox OrderName|checkbox ReverseOrderName|button FiltersName"
        + "|button RandomizeField|checkbox RandomizeField|checkbox RandomizeDungeons|checkbox RandomizeDungeonBosses"
        + "|checkbox RandomizeFieldBosses|button RandomizeCages|checkbox RandomizeCages|checkbox RandomizeEggs"
        + "|checkbox RandomizeAllArea|checkbox RandomizeSingleSpawns",
    AreaGroupType: "radiogroup AreaGroupTypeCategoryName|radio MethodFull|radio MethodCustomSize"
        + "|spinbutton MethodCustomSize Count|radio MethodLocalSwap|radio MethodGlobalSwap|more MethodGlobalSwap"
        + "|radio MethodNone|spinbutton VanillaPlus Chance %|switch VanillaPlus|more VanillaMerge|switch VanillaMerge"
        + "|switch VanillaPlusFilter|switch VanillaMergeFilter",
    SpawnGroupSettings: "radiogroup SpawnGroupTypeGroupName|radio GroupVanilla|radio GroupRandom"
        + "|switch FieldBossExtended|spinbutton GroupMin Minimum|spinbutton GroupMin Maximum"
        + "|spinbutton GroupMinBoss Minimum|spinbutton GroupMinBoss Maximum|switch MultiBoss|switch VanillaRestrict"
        + "|spinbutton RarityLevelBoost Rarity67|spinbutton RarityLevelBoost Rarity8Up|switch RarityLevelBoost"
        + "|more Rarity9UpBossOnly|switch Rarity9UpBossOnly|switch Rarity8UpSolo|switch Rarity8UpSanity"
        + "|switch MixHumanAndPal|switch SeparateAggroHumans|more BossesEverywhere|spinbutton BossesEverywhere Chance %"
        + "|switch BossesEverywhere|spinbutton BossesEverywhereDungeons Chance %|switch BossesEverywhereDungeons"
        + "|spinbutton BossEggs Chance %|switch BossEggs|switch SeparateFlying|switch AllowCagedHumans"
        + "|switch StartSheepBall|spinbutton MaxCageRarity",
    Probability: "switch EqualizeAreaRarity|radiogroup WeightTypeGroupName|radio WeightTypeUniform"
        + "|more WeightTypeUniform|spinbutton WeightTypeUniform Minimum|spinbutton WeightTypeUniform Maximum"
        + `|radio WeightTypeCustom|${_rarities.map(rarity => `spinbutton WeightCustom ${String(rarity)}`).join("|")}`
        + "|more WeightCustomMode|combobox WeightCustomMode|spinbutton HumanRarity|spinbutton HumanBossRarity"
        + "|more WeightAdjustProbability|switch WeightAdjustProbability|switch WeightPrioritizeBoss"
        + "|spinbutton HumanWeight %|spinbutton HumanWeightAggro %|more WeightNightOnly|spinbutton WeightNightOnly"
        + "|more OverflowFixMode|combobox OverflowFixMode",
    PossiblePalSpawns: "searchbox SearchCharactersHint|combobox OrderName|checkbox ReverseOrderName"
        + "|button FiltersName|button SpawnPals|checkbox SpawnPals|button SpawnHumans|checkbox SpawnHumans"
        + "|checkbox SpawnPolice|checkbox SpawnGuards|checkbox SpawnTraders|checkbox SpawnPalTraders"
        + "|button SpawnTowerBosses|more SpawnTowerBosses|checkbox SpawnTowerBosses|button SpawnAlphas"
        + "|checkbox SpawnAlphas|checkbox SpawnRaidBosses|button SpawnPredators|checkbox SpawnPredators"
        + "|checkbox SpawnHumanBosses|checkbox SpawnSpecial|checkbox SpawnTerraria|checkbox SpawnTerrariaBosses"
        + "|more SpawnTowerHumans|checkbox SpawnTowerHumans|checkbox SpawnPolicePals|checkbox SpawnUselessHumans"
        + "|checkbox SpawnVillagers|button SpawnAdditionalSymbols|checkbox SpawnAdditionalSymbols",
    LevelAdjustment: "more FieldLevel|spinbutton FieldLevel %|more DungeonLevel|spinbutton DungeonLevel %"
        + "|more FieldBossLevel|spinbutton FieldBossLevel %|more DungeonBossLevel|spinbutton DungeonBossLevel %"
        + "|more PredatorLevel|spinbutton PredatorLevel %|more CageLevel|spinbutton CageLevel %"
        + "|spinbutton EnableLevelCap Level|switch EnableLevelCap|spinbutton BossAddLevel %|more ForceAddLevel"
        + "|switch ForceAddLevel|more LevelScaleMode|combobox LevelScaleMode|spinbutton RandomLevelMin Minimum"
        + "|spinbutton RandomLevelMin Maximum",
    IndividualCountMultiplier: "spinbutton BaseCountMin Minimum|spinbutton BaseCountMin Maximum"
        + "|spinbutton FieldCount %|spinbutton DungeonCount %|spinbutton FieldBossCount %|spinbutton DungeonBossCount %"
        + "|spinbutton PredatorCount %|spinbutton CountClampMin Minimum|spinbutton CountClampMin Maximum"
        + "|spinbutton CountClampFirstMin Minimum|spinbutton CountClampFirstMin Maximum"
        + "|spinbutton CountClampBossMin Minimum|spinbutton CountClampBossMin Maximum"
        + "|spinbutton CountClampFirstBossMin Minimum|spinbutton CountClampFirstBossMin Maximum",
    AdditionalSettings: "switch AutoRestoreName|spinbutton RandomSeed Seed|switch RandomSeed SeedLock|switch NightOnly"
        + "|switch NightOnlyDungeons|switch NightOnlyDungeonBosses|switch NightOnlyBosses"
        + "|spinbutton EggRespawnHours Hours|spinbutton EggRespawnHours Minutes|spinbutton EggRespawnHours Seconds",
};

/** The roles of the controls and of the parts that a reader names, in the words of every engine. */
const _roles: readonly string[] = ["button", "checkbox", "switch", "radio", "spinbutton", "combobox", "searchbox",
    "textbox", "separator", "radiogroup", "region", "heading", "tab", "tablist", "tabpanel"];

/** The name of the control of a setting. */
function SettingName(name: string, part: string | undefined): string {
    const label = Words(`${name}SettingName`);

    if (part === undefined) {
        return label;
    }

    return `${label}: ${/^\d+$/.test(part) ? Words("RarityText", part) : Words(`${part}ControlName`)}`;
}

/** The line of the entry: its role and its name. */
function Line(entry: string): string {
    const [, role = "", name = "", part, percent] = /^(\w+) (\w+)(?: (\w+))?( %)?$/.exec(entry) ?? [];

    if (/(?:Name|Hint)$/.test(name)) {
        return `${role} ${Words(name)}`;
    }

    return role === "more" ? `button ${Words("ShowMoreText")} ${SettingName(name, part)}`
        : `${role} ${SettingName(name, part)}${percent === undefined ? "" : " (%)"}`;
}

/** The lines of the frame of the window with one tab of the title, and of its page. */
function FrameLines(title: string): readonly string[] {
    return [`tablist ${Words("TabListName")}`, `tab ${title}`, `button ${Words("CloseTabButtonName")} ${title}`,
        `tabpanel ${title}`, ..._frame.map(Line)];
}

/** The lines of a panel, without the border between it and the next part. */
function PanelLines(name: string): readonly string[] {
    const title = Words(`${name}PanelName`);
    return [`region ${title}`, `heading ${title}`, `button ${Words("MovePanelButtonName", title)}`,
        `button ${Words("HidePanelButtonName", title)}`];
}

/** The lines of the box of a game file in a browser that can remember files. */
function FileLines(file: string): readonly string[] {
    return [`button ${Words("ChooseFileButtonName")} ${file}`, `textbox ${file}`,
        `button ${Words("ChooseUnkeptFileButtonName")} ${file}`];
}

/** The lines that a reader has to get of the page. */
export function PageLines(page: string): readonly string[] {
    const frame = FrameLines(Words(`${page}PageName`));

    switch (page) {
        case "NewTab":
            return [...frame, `textbox ${Words("SearchPagesHint")}`,
                ...AllPages.map(name => `button ${Words(`${name}PageName`)}`)];
        case "RandomizerGenerate":
            return [...frame, ...PanelLines("GenerationStatus"), ...PanelLines("Results"),
                `separator ${Words("GenerationStatusPanelName")}, ${Words("MainPartName")}`,
                `separator ${Words("GenerationStatusPanelName")}`];
        case "SpawnEditor":
            return [...frame, ...PanelLines("SpawnAreas"), `separator ${Words("SpawnAreasPanelName")}`];
        default:
            return [...frame, ...PanelLines("Categories"), `separator ${Words("CategoriesPanelName")}`,
                ...["SetupCategoryName", "LicensesCategoryName"].map(name => `button ${Words(name)}`),
                `combobox ${Words("LanguageButtonName")}`, ...FileLines(GamePaths.Archive),
                ...FileLines(GamePaths.Mappings),
                `button ${Words("TestFilesButtonName")}`, ...["GameFilesSectionName", "DatesSectionName"]
                    .flatMap(name => [`region ${Words(name)}`, `heading ${Words(name)}`]),
                ...["DateOrderName", "DateSeparatorName", "ClockName"].map(name => `combobox ${Words(name)}`),
                ...["DateExampleName", "FileDateFormatName", "FileNameExampleName"]
                    .map(name => `textbox ${Words(name)}`)];
    }
}

/** The lines that a reader has to get of the category of the randomizer, apart from the buttons for its history. */
export function CategoryLines(category: RandomizerCategory): readonly string[] {
    const title = Words(`${category}CategoryName`);
    return [...FrameLines(Words("RandomizerSettingsPageName")), ...PanelLines("Categories"),
        `separator ${Words("CategoriesPanelName")}`,
        ...RandomizerCategories.map(name => `button ${Words(`${name}CategoryName`)}`),
        `region ${title}`, `heading ${title}`, ..._categories[category].split("|").map(Line)];
}

/** What the reader gets too much with + and what it lacks with -, or nothing. */
export function Difference(read: readonly string[], wanted: readonly string[]): string {
    const lines = read.filter(line => _roles.includes(line.split(" ")[0] ?? ""));
    const all = [...new Set([...lines, ...wanted])];
    return all.flatMap(line => {
        const [count, needed] = [lines, wanted].map(list => list.filter(one => one === line).length);
        return count === needed ? [] : [`${(count ?? 0) > (needed ?? 0) ? "+" : "-"} ${line}`];
    }).join("\n");
}