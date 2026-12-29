import type { ReactNode } from "react";
import { useStore } from "zustand";
import { DescriptionButtonWords } from "../Settings/DescriptionButtonWords.ts";
import { SwitchRow } from "../Settings/SwitchRow.tsx";
import { TextOf, type Texts } from "../Texts/Texts.ts";
import type { IRandomizerCommands } from "./IRandomizerCommands.ts";

/** What the row of Auto-Restore Settings shows and acts on. */
interface IAutoRestoreRowProperties {
    /** The settings of the randomizer. */
    readonly Randomizer: IRandomizerCommands;

    /** The texts of the UI. */
    readonly Texts: Texts;
}

/** The row with the switch that chooses whether each start brings back the saved values. */
export function AutoRestoreRow({ Randomizer: randomizer, Texts: texts }: IAutoRestoreRowProperties): ReactNode {
    const { AutoRestore: autoRestore } = useStore(randomizer.State);
    return <SwitchRow Label={TextOf(texts, "AutoRestoreName")} Description={TextOf(texts, "AutoRestoreDescription")}
        ButtonWords={DescriptionButtonWords(texts)} IsDisabled={false} IsOn={autoRestore} OnSwitch={isOn => {
            randomizer.ChooseAutoRestore(isOn);
        }} />;
}