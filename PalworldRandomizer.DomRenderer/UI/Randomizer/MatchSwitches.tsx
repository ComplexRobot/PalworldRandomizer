import { type ReactNode, useState } from "react";
import { useStore } from "zustand";
import { type Texts, TextWith } from "../Texts/Texts.ts";
import type { GroupMembers } from "./GroupMembers.ts";
import type { IRandomizerCommands } from "./IRandomizerCommands.ts";
import { ChangingMembers, CountOf } from "./MemberSwitches.ts";
import { RandomizerSettings } from "./RandomizerSettings.ts";

/** What the two buttons for all matches show and act on. */
interface IMatchSwitchesProperties {
    /** The members that match, by their groups. */
    readonly Matches: GroupMembers;

    /** The internal names of the settings that have no effect now, whose members stay as they are. */
    readonly Disabled: ReadonlySet<string>;

    /** The settings of the randomizer. */
    readonly Randomizer: IRandomizerCommands;

    /** The texts of the UI. */
    readonly Texts: Texts;
}

/** What a press on one of the buttons did. */
interface ISwitchResult {
    /** The members that matched then. */
    readonly Matches: GroupMembers;

    /** What the page says about it. */
    readonly Text: string;
}

/** Whether the buttons turn the matches on or off. */
const _directions = [true, false] as const;

/**
 * Two buttons that turn every member that matches on or off, also in the closed groups. Each says how many it changes.
 * One that would change none is disabled but keeps its focus, so that the keyboard goes on from there after a press.
 * The result of a press shows until the search, a filter or the order changes.
 */
export function MatchSwitches(properties: IMatchSwitchesProperties): ReactNode {
    const { Matches: allMatches, Disabled: disabled, Randomizer: randomizer, Texts: texts } = properties;
    const matches = new Map([...allMatches].filter(([group]) => !disabled.has(group)));
    const state = useStore(randomizer.State);
    const [result, setResult] = useState<ISwitchResult | null>(null);
    return <>
        {_directions.map(isOn => {
            const changing = ChangingMembers(matches, RandomizerSettings, state, isOn);
            const count = CountOf(changing);
            return <button type="button" className="flat-button framed-button match-switch" key={String(isOn)}
                aria-disabled={count === 0} onClick={() => {
                    if (count !== 0) {
                        randomizer.ChangeMembers(changing, isOn);
                        setResult({
                            Matches: allMatches,
                            Text: TextWith(texts, isOn ? "TurnedOnText" : "TurnedOffText", String(count)),
                        });
                    }
                }}>
                {TextWith(texts, isOn ? "TurnOnMatchesName" : "TurnOffMatchesName", String(count))}
            </button>;
        })}
        <span className="switch-result" role="status">{result?.Matches === allMatches && result.Text}</span>
    </>;
}