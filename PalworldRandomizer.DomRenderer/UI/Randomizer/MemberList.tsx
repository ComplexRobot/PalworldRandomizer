import { memo, type ReactNode, useCallback, useMemo, useState } from "react";
import { useStore } from "zustand";
import type { IPageServices } from "../Pages/IPageServices.ts";
import { LongList } from "../Shared/LongList.tsx";
import { VisibleParts } from "../Shared/VisibleParts.ts";
import type { Texts } from "../Texts/Texts.ts";
import type { IListedMember } from "./IListedMember.ts";
import type { MemberKind } from "./MemberKind.ts";
import { MemberRow } from "./MemberRow.tsx";
import { IsMemberDisabled, IsMemberOn, KeptAreas } from "./MemberRules.ts";
import { RandomizerSettings } from "./RandomizerSettings.ts";

/** What the list of a group shows and acts on. */
interface IMemberListProperties {
    /** The internal name of the setting of the group. */
    readonly Group: string;

    /** What the members are. */
    readonly Kind: MemberKind;

    /** The members that show, in their order. */
    readonly Members: readonly IListedMember[];

    /** Whether the whole group is disabled. */
    readonly IsDisabled: boolean;

    /** What the pages of all tabs show and change together. */
    readonly Services: IPageServices;

    /** The texts of the UI. */
    readonly Texts: Texts;
}

/** Draws the list, which follows the changes of its own group and of the areas that stay as they are in the game. */
function DrawMemberList(properties: IMemberListProperties): ReactNode {
    const { Group: group, IsDisabled: isDisabled, Services: services } = properties;
    const { Randomizer: randomizer } = services;
    const values = useStore(randomizer.State, state => state.Values);
    const changedNames = useStore(randomizer.State, state => state.ChangedMembers[group]);
    const changed = useMemo(() => new Set(changedNames), [changedNames]);
    const keptAreas = useMemo(() => KeptAreas(RandomizerSettings, values), [values]);
    const [visible] = useState(() => new VisibleParts());
    const onSwitch = useCallback((name: string, isOn: boolean) => {
        randomizer.ChangeMember({ Group: group, Name: name, IsOn: isOn });
    }, [randomizer, group]);
    return <LongList>
        {properties.Members.map(member => <li key={member.Name}>
            <MemberRow Member={member} Kind={properties.Kind}
                IsOn={IsMemberOn(values[group] === true, changed, member.Name)}
                IsDisabled={IsMemberDisabled(isDisabled, keptAreas, member.Name)} Icons={services.Icons}
                Visible={visible} Texts={properties.Texts} OnSwitch={onSwitch} />
        </li>)}
    </LongList>;
}

/**
 * The members of a group, each with a switch of its own. React draws the list anew only when one of its properties
 * changes or one of the settings that it follows.
 */
export const MemberList: (properties: IMemberListProperties) => ReactNode = memo(DrawMemberList);