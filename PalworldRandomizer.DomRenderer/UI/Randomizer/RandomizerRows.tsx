import type { ReactNode } from "react";
import { useStore } from "zustand";
import { ChoiceRow } from "../Settings/ChoiceRow.tsx";
import { ControlsRow } from "../Settings/ControlsRow.tsx";
import { DescriptionButtonWords } from "../Settings/DescriptionButtonWords.ts";
import type { IRowLook } from "../Settings/IRowLook.ts";
import type { IRowPart } from "../Settings/IRowPart.ts";
import type { ISettingOption } from "../Settings/ISettingOption.ts";
import { OptionRows } from "../Settings/OptionRows.tsx";
import { SettingRow } from "../Settings/SettingRow.tsx";
import { SwitchRow } from "../Settings/SwitchRow.tsx";
import type { Texts } from "../Texts/Texts.ts";
import { CategoryBlocks } from "./CategoryBlocks.ts";
import { ChosenOption } from "./ChosenOption.ts";
import { IsRowDisabled } from "./DisabledSettings.ts";
import { DisabledNow } from "./GroupState.ts";
import type { IRandomizerCommands } from "./IRandomizerCommands.ts";
import type { IRandomizerRow } from "./IRandomizerRow.ts";
import type { IRandomizerSetting } from "./IRandomizerSetting.ts";
import type { IRandomizerView } from "./IRandomizerView.ts";
import type { IRowBlock } from "./IRowBlock.ts";
import type { RandomizerCategory } from "./RandomizerCategory.ts";
import { RandomizerSettings, SettingsOf } from "./RandomizerSettings.ts";
import { SettingControl } from "./SettingControl.tsx";
import { SettingNamed } from "./SettingNamed.ts";
import { ChoiceName, ControlName, OptionGroupName, RowDescription, RowName } from "./SettingTexts.ts";

/** What the rows of a category show and act on. */
interface IRandomizerRowsProperties {
    /** The category. */
    readonly Category: RandomizerCategory;

    /** The settings of the randomizer. */
    readonly Randomizer: IRandomizerCommands;

    /** The texts of the UI. */
    readonly Texts: Texts;
}

/** What one row shows and does. */
interface IRowProperties {
    /** The row. */
    readonly Row: IRandomizerRow;

    /** The values of the settings, and where a change goes. */
    readonly View: IRandomizerView;
}

/** What the rows of a group of options show and do. */
interface IOptionGroupProperties {
    /** The group. */
    readonly Group: IRowBlock;

    /** The values of the settings, and where a change goes. */
    readonly View: IRandomizerView;
}

/** The texts of the row and whether it is disabled, as the component of each kind of row takes them. */
function LookOf(row: IRandomizerRow, { Texts: texts, Disabled: disabled }: IRandomizerView): Required<IRowLook> {
    return {
        Label: RowName(row.Name, texts),
        Description: RowDescription(row.Name, texts),
        ButtonWords: DescriptionButtonWords(texts),
        IsDisabled: IsRowDisabled(row, disabled),
    };
}

/** The setting as one of several controls of its row. */
function PartOf(setting: IRandomizerSetting, view: IRandomizerView): IRowPart {
    return {
        Caption: ControlName(setting, view.Texts),
        IsDisabled: view.Disabled.has(setting.Name),
        Draw: attributes => <SettingControl Setting={setting} View={view} Attributes={attributes} />,
    };
}

/** The settings that share the row with the first one, or no member when that one has the row to itself. */
function PartsAfterFirst({ Name: name, Settings: settings }: IRandomizerRow,
    view: IRandomizerView): Pick<ISettingOption<string>, "Parts"> {
    const others = settings.filter(setting => setting.Name !== name);
    return others.length === 0 ? {} : { Parts: others.map(setting => PartOf(setting, view)) };
}

/** The options of a group, of which the user chooses one. */
function OptionGroup({ Group: group, View: view }: IOptionGroupProperties): ReactNode {
    const options = group.Rows.map((row): ISettingOption<string> => ({
        Name: row.Name, ...LookOf(row, view), ...PartsAfterFirst(row, view),
    }));
    return <OptionRows Label={OptionGroupName(group.Name, view.Texts)} Options={options}
        Current={ChosenOption(options.map(option => option.Name), view.Values)} OnChoose={name => {
            view.OnChange(name, true);
        }} />;
}

/** The row of a setting that is no option, in the form for the value of its first setting. */
function RandomizerRow({ Row: row, View: view }: IRowProperties): ReactNode {
    const first = SettingNamed(row.Settings, row.Name);
    const value = view.Values[first.Name];
    const look = LookOf(row, view);

    if (typeof value === "boolean") {
        return <SwitchRow {...look} {...PartsAfterFirst(row, view)} IsOn={value} OnSwitch={isOn => {
            view.OnChange(first.Name, isOn);
        }} />;
    }

    if (typeof value === "string" && first.Choices !== null) {
        return <ChoiceRow {...look} Choices={first.Choices} Current={value}
            NameOf={choice => ChoiceName(first, choice, view.Texts)} OnChoose={choice => {
                view.OnChange(first.Name, choice);
            }} />;
    }

    if (row.Settings.length === 1) {
        return <SettingRow {...look}>
            {attributes => <SettingControl Setting={first} View={view} Attributes={attributes} />}
        </SettingRow>;
    }

    return <ControlsRow {...look} Parts={row.Settings.map(setting => PartOf(setting, view))} />;
}

/**
 * The rows of the settings of a category, which follow each change of any setting. The internal names are their keys,
 * so that no row, and no unfinished entry in it, stays for a setting of another category.
 */
export function RandomizerRows(properties: IRandomizerRowsProperties): ReactNode {
    const { Randomizer: randomizer, Texts: texts } = properties;
    const state = useStore(randomizer.State);
    const members = useStore(randomizer.Members);
    const view: IRandomizerView = {
        Values: state.Values,
        Disabled: DisabledNow(RandomizerSettings, state, members),
        Texts: texts,

        /** Hands the change to the settings, which keep every value good. */
        OnChange(name, value) {
            randomizer.ChangeValue(name, value);
        },
    };
    return CategoryBlocks(SettingsOf(properties.Category)).map(block => block.IsGroup
        ? <OptionGroup key={block.Name} Group={block} View={view} />
        : block.Rows.map(row => <RandomizerRow key={row.Name} Row={row} View={view} />));
}