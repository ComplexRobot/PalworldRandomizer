import type { ReactNode } from "react";
import { useStore } from "zustand";
import { SymbolText } from "../Shared/SymbolText.tsx";
import { type Texts, TextWith } from "../Texts/Texts.ts";
import type { GroupMembers } from "./GroupMembers.ts";
import type { IRandomizerCommands } from "./IRandomizerCommands.ts";
import { CountOf, ShownSwitchOf } from "./MemberSwitches.ts";
import { RandomizerSettings } from "./RandomizerSettings.ts";

/** What the switch for all members that show acts on. */
interface IShownSwitchProperties {
    /** The members that show, by their groups. Those of a closed group count too. */
    readonly Shown: GroupMembers;

    /** The internal names of the settings that have no effect now, whose members stay as they are. */
    readonly Disabled: ReadonlySet<string>;

    /** The settings of the randomizer. */
    readonly Randomizer: IRandomizerCommands;

    /** The texts of the UI. */
    readonly Texts: Texts;
}

/** The symbol in the box and what assistive technology tells of each state. */
const _looks = {
    On: { Symbol: "Checkmark", Checked: true },
    Mixed: { Symbol: "Subtract", Checked: "mixed" },
    Off: { Symbol: null, Checked: false },
} as const;

/**
 * The tick box for all members that show, also in the closed groups. A click turns them on, or off once all are on. Its
 * name says so with the number of the members that change.
 */
export function ShownSwitch(properties: IShownSwitchProperties): ReactNode {
    const { Randomizer: randomizer } = properties;
    const { State: shownState, TurnsOn: turnsOn, Changing: changing } = ShownSwitchOf(properties.Shown,
        properties.Disabled, RandomizerSettings, useStore(randomizer.State));
    const { Symbol: symbol, Checked: checked } = _looks[shownState];
    const count = CountOf(changing);
    const name = TextWith(properties.Texts, turnsOn ? "SelectShownName" : "DeselectShownName", String(count));
    return <button type="button" role="checkbox" className="flat-button shown-switch" aria-checked={checked}
        aria-label={name} title={name} disabled={count === 0} onClick={() => {
            randomizer.ChangeMembers(changing, turnsOn);
        }}>
        <span className="tick-box">{symbol !== null && <SymbolText Name={symbol} IsSmall />}</span>
    </button>;
}