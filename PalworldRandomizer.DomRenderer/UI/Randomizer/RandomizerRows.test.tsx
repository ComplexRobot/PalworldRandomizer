import Assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { act, cleanup, fireEvent } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import EnglishTexts from "../../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import { Settle } from "../GameFiles/TestSettle.ts";
import { DescriptionStart } from "../Settings/DescriptionStart.ts";
import { LessName, MoreName } from "../Settings/TestDescriptionButtons.ts";
import { AddLayout } from "../Shared/TestLayout.ts";
import { TypeAtOnce } from "../Shared/TypeAtOnce.ts";
import { DisabledSettings } from "./DisabledSettings.ts";
import type { IRandomizerSetting } from "./IRandomizerSetting.ts";
import type { IRandomizerState } from "./IRandomizerState.ts";
import { RandomizerCategories, type RandomizerCategory } from "./RandomizerCategory.ts";
import { RandomizerRules } from "./RandomizerRules.ts";
import { RandomizerSettings, SettingsOf } from "./RandomizerSettings.ts";
import { SavedRandomizer } from "./SavedRandomizer.ts";
import { RowsOf } from "./SettingRows.ts";
import { ControlName, RowDescription, RowName } from "./SettingTexts.ts";
import type { SettingValue } from "./SettingValue.ts";
import type { SettingValues } from "./SettingValues.ts";
import { DrawCategory, GroupMaximum, GroupMinimum } from "./TestCategory.tsx";
import { SmallGame } from "./TestGameLists.ts";
import { ValuesWith } from "./TestRandomizerValues.ts";
import { DefaultWeights } from "./TestWeights.ts";

/** A change of one setting by its control. */
interface IControlChange {
    /** The category that shows the control. */
    readonly Category: RandomizerCategory;

    /** The accessible name of the control. */
    readonly Control: string;

    /** The text to type or the choice to take, or null for a click. */
    readonly Entry: string | null;

    /** The internal name of the setting. */
    readonly Setting: string;

    /** The value that the setting then has. */
    readonly Value: SettingValue;
}

/** The name of the switch that no entry of Settings.yaml holds. */
const _autoRestore = "Auto-Restore Settings";

/** The name of the box with the random seed. */
const _seed = "Random Seed: Seed";

/** The name of the switch that keeps the random seed. */
const _seedLock = "Random Seed: Lock Seed";

/** The name of the option that leaves the groups as they are in the game. */
const _noRandomization = "No Randomization";

/** The name of the dropdown that chooses how the settings of the levels apply. */
const _scaleMode = "Scale Mode";

/** The name of the box that scales the levels in dungeons. */
const _dungeonLevel = "Dungeon (%)";

/** The selector of the button of a long description. */
const _descriptionButton = ".description-button";

/** One change by each kind of control, alone in its row and beside others. */
const _changes: readonly IControlChange[] = [
    { Category: "AreaSelections", Control: "Overworld Pals", Entry: null, Setting: "RandomizeField", Value: false },
    { Category: "PossiblePalSpawns", Control: "Additional Symbols", Entry: null, Setting: "SpawnAdditionalSymbols",
        Value: true },
    { Category: "AreaGroupType", Control: "Global Species Swap", Entry: null, Setting: "MethodGlobalSwap",
        Value: true },
    { Category: "SpawnGroupSettings", Control: "Boss Eggs: Percentage (%)", Entry: "40", Setting: "BossEggsChance",
        Value: 40 },
    { Category: "Probability", Control: "Group Weight Mode", Entry: "Rarity Maximum", Setting: "WeightCustomMode",
        Value: "Rarity Maximum" },
    { Category: "Probability", Control: "Night-Only Weight Multiplier", Entry: "0.25", Setting: "WeightNightOnly",
        Value: 0.25 },
    { Category: "Probability", Control: "Weight Of Each Rarity: Rarity 20", Entry: "7", Setting: "WeightCustom",
        Value: DefaultWeights.with(20, 7) },
    { Category: "LevelAdjustment", Control: _dungeonLevel, Entry: "250", Setting: "DungeonLevel", Value: 250 },
    { Category: "IndividualCountMultiplier", Control: "Count Min/Max: Maximum", Entry: "9", Setting: "CountClampMax",
        Value: 9 },
    { Category: "AdditionalSettings", Control: _seedLock, Entry: null, Setting: "RandomSeedLocked", Value: true },
    { Category: "AdditionalSettings", Control: "Egg Respawn Time: Minutes", Entry: "30", Setting: "EggRespawnMinutes",
        Value: 30 },
];

/** Changes of the default values that together leave most settings without an effect. */
const _states: readonly SettingValues[] = [
    {},
    { MethodFull: false, MethodNone: true, RandomSeedLocked: true },
    { LevelScaleMode: "Random", GroupVanilla: true, GroupRandom: false, WeightTypeCustom: false,
        WeightTypeUniform: true },
    { RandomizeField: false, RandomizeDungeons: false, RandomizeDungeonBosses: false, RandomizeFieldBosses: false,
        RandomizeCages: false, RandomizeEggs: false, RandomizeAllArea: false, RandomizeSingleSpawns: false },
];

/**
 * The accessible name of the control of the setting. A switch or an option that begins its row has the name of the row
 * alone.
 */
function NameOf(setting: IRandomizerSetting): string {
    const row = RowName(setting.Row, EnglishTexts);
    const isWholeRow = setting.Control === null || (setting.Name === setting.Row && setting.Type === "bool");
    const name = isWholeRow ? row : `${row}: ${ControlName(setting, EnglishTexts)}`;
    return setting.Unit === null ? name : `${name} (${setting.Unit})`;
}

/** The controls of all settings that show, without the buttons of descriptions. The editor of the weights is one. */
function Controls(): readonly HTMLElement[] {
    return Array.from(document.querySelectorAll<HTMLElement>(".setting-row [aria-label]"))
        .filter(control => !control.matches(`.rarity-weight *, ${_descriptionButton}`));
}

/** The accessible name of the element. */
function LabelOf(element: Element): string {
    return element.getAttribute("aria-label") ?? "";
}

/** The input or the dropdown with the accessible name. */
function ControlNamed(name: string): HTMLInputElement | HTMLSelectElement {
    const control = Array.from(document.querySelectorAll<HTMLInputElement | HTMLSelectElement>("input, select"))
        .find(input => LabelOf(input) === name);
    Assert.ok(control, name);
    return control;
}

/** Whether the element with the control of a setting is disabled. */
function IsDisabled(control: HTMLElement): boolean {
    return control.matches(":disabled") || control.dataset.disabled === "true";
}

/** The ids of the elements that the controls of the row name as their description, each once. */
function DescriptionIds(row: Element): readonly (string | null)[] {
    return [...new Set(Array.from(row.querySelectorAll("[aria-describedby]"),
        control => control.getAttribute("aria-describedby")))];
}

/** The ids of the description of the row and of the warning about its group, if it has one, as a control names them. */
function ShownIds(row: Element, description: Element): string {
    const warning = row.parentElement?.querySelector(":scope > .group-warning");
    return warning ? `${description.id} ${warning.id}` : description.id;
}

/** The description as an element tells it whose paragraphs and items stand in elements of their own. */
function PlainText(description: string): string {
    return description.replaceAll(/\n+(?:- )?/g, "");
}

/** The description in the row, and the name of its button, or undefined without one. */
function ShownDescription(row: Element): readonly (string | null | undefined)[] {
    return [row.querySelector(".setting-description")?.textContent,
        row.querySelector(_descriptionButton)?.getAttribute("aria-label")];
}

/** Requires the row of the name to show the start of the long description, and the whole one between two clicks. */
async function RequireLongDescription(row: Element, name: string, whole: string, start: string): Promise<void> {
    const cut = [`${start}…`, MoreName(name)];
    const button = row.querySelector(_descriptionButton);
    Assert.ok(button, name);
    Assert.deepEqual(ShownDescription(row), cut);
    await userEvent.click(button);
    Assert.deepEqual(ShownDescription(row), [PlainText(whole), LessName(name)]);
    await userEvent.click(button);
    Assert.deepEqual(ShownDescription(row), cut);
}

/**
 * Requires the row of the name to show the description, or its start with the button when it is long, and each control
 * of the row to name the whole one. Returns whether it is long.
 */
async function RequireDescription(row: Element, name: string, whole: string): Promise<boolean> {
    const start = DescriptionStart(whole);
    const description = row.querySelector(".setting-description");
    const named = start === null ? description : description?.nextElementSibling;

    if (start === null) {
        Assert.deepEqual(ShownDescription(row), [PlainText(whole), undefined]);
    } else {
        await RequireLongDescription(row, name, whole, start);
    }

    Assert.ok(named, name);
    Assert.equal(PlainText(named.textContent), PlainText(whole), name);
    Assert.deepEqual(DescriptionIds(row), [ShownIds(row, named)], name);
    return start !== null;
}

/** What the control shows: whether it is on, or its text or choice. */
function ShownBy(control: HTMLInputElement | HTMLSelectElement): boolean | string {
    return control.matches("[type=checkbox], [type=radio]") ? control.matches(":checked") : control.value;
}

/** What the control of the name shows, and whether it and its whole row are disabled. */
function LookOf(name: string): readonly [boolean | string, boolean, boolean] {
    const control = ControlNamed(name);
    return [ShownBy(control), control.disabled, control.closest(".setting-row[data-disabled=true]") !== null];
}

/** Clicks the control, takes the choice or types the text and leaves the box. */
async function Use(name: string, entry: string | null = null): Promise<void> {
    const control = ControlNamed(name);

    if (entry === null) {
        await userEvent.click(control);
    } else if (control.matches("select")) {
        await userEvent.selectOptions(control, entry);
    } else {
        TypeAtOnce(control, entry);
        fireEvent.blur(control);
    }
}

/** Requires that exactly the settings of the category without an effect are disabled with these changes. */
function RequireDisabled(category: RandomizerCategory, changes: SettingValues): void {
    DrawCategory(category, changes);
    const disabled = DisabledSettings(RandomizerSettings, ValuesWith(changes));
    const names = SettingsOf(category).filter(setting => disabled.has(setting.Name)).map(NameOf);
    Assert.deepEqual(Controls().filter(IsDisabled).map(LabelOf).sort(), names.sort());
    cleanup();
}

/** The settings that the newest text of the storage holds, all of which have to be good. */
function SavedIn(texts: readonly string[]): IRandomizerState {
    const { State: state, Wrong: wrong } = SavedRandomizer(RandomizerRules(), texts.at(-1) ?? "");
    Assert.deepEqual(wrong, []);
    return state;
}

AddLayout();
afterEach(cleanup);

await test("the page shows each setting once in the rows of its category", () => {
    const shown = RandomizerCategories.map(category => {
        DrawCategory(category);
        const settings = SettingsOf(category);
        const others = category === "AdditionalSettings" ? [_autoRestore] : [];
        Assert.deepEqual(Controls().map(LabelOf).sort(), [...settings.map(NameOf), ...others].sort());
        Assert.deepEqual(Array.from(document.querySelectorAll(".setting-label"), label => label.textContent),
            [...RowsOf(settings).map(row => RowName(row.Name, EnglishTexts)), ...others]);
        cleanup();
        return settings.length;
    });
    Assert.equal(shown.reduce((sum, count) => sum + count), RandomizerSettings.length);
});

await test("each row shows its description or cuts it, and each of its controls names the whole one", async () => {
    const long: string[] = [];

    for (const category of RandomizerCategories) {
        DrawCategory(category);
        const rows = Array.from(document.querySelectorAll(".setting-row"));

        for (const [place, { Name: row }] of RowsOf(SettingsOf(category)).entries()) {
            const shown = rows[place];
            Assert.ok(shown, row);
            const isLong = await RequireDescription(shown, RowName(row, EnglishTexts),
                RowDescription(row, EnglishTexts));
            long.push(...isLong ? [row] : []);
        }

        cleanup();
    }

    Assert.ok(long.includes("LevelScaleMode") && !long.includes("RandomizeField"));
});

await test("each kind of control changes its setting at once and saves it, and the next start shows it", async () => {
    for (const { Category: category, Control: name, Entry: entry, Setting: setting, Value: value } of _changes) {
        const texts: string[] = [];
        const randomizer = DrawCategory(category, {}, texts);
        await Use(name, entry);
        const { Values: values } = randomizer.State.getState();
        const shown = ShownBy(ControlNamed(name));
        Assert.deepEqual(values[setting], value, name);
        Assert.equal(shown, entry ?? value, name);
        await Settle();
        Assert.deepEqual([texts.length, SavedIn(texts).Values], [1, values], name);
        cleanup();
        DrawCategory(category, SavedIn(texts).Values);
        Assert.equal(ShownBy(ControlNamed(name)), shown, name);
        cleanup();
    }
});

await test("an option takes the place of the chosen one, and each group has a name for a screen reader", async () => {
    const randomizer = DrawCategory("AreaGroupType");
    await Use(_noRandomization);
    const { MethodFull: wasFull, MethodNone: isNone } = randomizer.State.getState().Values;
    Assert.deepEqual([wasFull, isNone], [false, true]);
    Assert.deepEqual(Array.from(document.querySelectorAll("[type=radio]:checked"), LabelOf), [_noRandomization]);
    DrawCategory("SpawnGroupSettings");
    DrawCategory("Probability");
    Assert.deepEqual(Array.from(document.querySelectorAll("[role=radiogroup]"), LabelOf),
        ["Area Group Type", "Spawn Group Type", "Weight Type"]);
});

await test("exactly the settings without an effect are disabled", () => {
    _states.forEach(changes => {
        RandomizerCategories.forEach(category => {
            RequireDisabled(category, changes);
        });
    });
});

await test("a change disables and enables other settings on the page at once, which keep their values", async () => {
    DrawCategory("LevelAdjustment", { DungeonLevel: 250 });
    const names = [_dungeonLevel, "Level Range: Minimum"];
    const first = [["250", false, false], ["1", true, true]];
    Assert.deepEqual(names.map(LookOf), first);
    await Use(_scaleMode, "Random");
    Assert.deepEqual(names.map(LookOf), [["250", true, true], ["1", false, false]]);
    await Use(_scaleMode, "Full");
    Assert.deepEqual(names.map(LookOf), first);
});

await test("a member that is on enables what depends on its group", () => {
    const randomizer = DrawCategory("SpawnGroupSettings", { RandomizeCages: false });
    const name = "Max Cage Rarity";
    Assert.deepEqual(LookOf(name), ["9", true, true]);
    act(() => {
        randomizer.UseGameLists(SmallGame);
        randomizer.ChangeMember({ Group: "RandomizeCages", Name: "Cage:A", IsOn: true });
    });
    Assert.deepEqual(LookOf(name), ["9", false, false]);
});

await test("a row of several controls is gray only while none of them has an effect", async () => {
    DrawCategory("AdditionalSettings", { RandomSeed: 5 });
    Assert.deepEqual(LookOf(_seed), ["5", true, false]);
    await Use(_seedLock);
    Assert.deepEqual(LookOf(_seed), ["5", false, false]);
    DrawCategory("SpawnGroupSettings", { MethodFull: false, MethodNone: true });
    Assert.deepEqual(LookOf(GroupMinimum), ["1", true, true]);
});

await test("the minimum of a range takes the maximum along, which stops at the minimum", async () => {
    DrawCategory("SpawnGroupSettings");
    const maximum = ControlNamed(GroupMaximum);
    await Use(GroupMinimum, "7");
    Assert.deepEqual([maximum.value, maximum.getAttribute("aria-valuemin")], ["7", "7"]);
    await Use(GroupMaximum, "2");
    Assert.equal(maximum.value, "7");
});

await test("the level cap limits the levels on the page, with 80 in its place while it is off", async () => {
    DrawCategory("LevelAdjustment", { LevelScaleMode: "Random" });
    const maximum = ControlNamed("Level Range: Maximum");
    Assert.deepEqual([maximum.value, maximum.getAttribute("aria-valuemax")], ["65", "80"]);
    await Use("Level Cap");
    await Use("Level Cap: Level", "40");
    Assert.deepEqual([maximum.value, maximum.getAttribute("aria-valuemax")], ["40", "40"]);
});

await test("Additional Settings ends with the switch for the next start, which is on and saves its state", async () => {
    const texts: string[] = [];
    const randomizer = DrawCategory("AdditionalSettings", {}, texts);
    const row = Array.from(document.querySelectorAll(".setting-row")).at(-1);
    Assert.equal(row?.querySelector(".setting-label")?.textContent, _autoRestore);
    Assert.equal(row.querySelector(".setting-description")?.textContent,
        "Will automatically save options between opening and closing of the app.");
    Assert.equal(ShownBy(ControlNamed(_autoRestore)), true);
    await Use(_autoRestore);
    await Settle();
    Assert.deepEqual([ShownBy(ControlNamed(_autoRestore)), SavedIn(texts).AutoRestore], [false, false]);
    await Use(_autoRestore);
    await Settle();
    Assert.deepEqual([randomizer.State.getState().AutoRestore, SavedIn(texts).AutoRestore], [true, true]);
});