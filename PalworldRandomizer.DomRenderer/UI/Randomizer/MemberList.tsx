import { memo, type ReactNode, useCallback, useMemo, useState } from "react";
import { useStore } from "zustand";
import type { IIconPictures } from "../Icons/IIconPictures.ts";
import { TileGrid } from "../Shared/TileGrid.tsx";
import { VisibleParts } from "../Shared/VisibleParts.ts";
import type { Texts } from "../Texts/Texts.ts";
import type { IListedMember } from "./IListedMember.ts";
import type { IMemberMarks } from "./IMemberMarks.ts";
import type { IRandomizerCommands } from "./IRandomizerCommands.ts";
import type { MemberKind } from "./MemberKind.ts";
import { IsMemberOn, KeptAreas } from "./MemberRules.ts";
import { MemberTile } from "./MemberTile.tsx";
import { RandomizerSettings } from "./RandomizerSettings.ts";

/** What the list of a group shows and acts on. */
interface IMemberListProperties {
    /** The internal name of the setting of the group. */
    readonly Group: string;

    /** What the members are. */
    readonly Kind: MemberKind;

    /** The members that show, in their order. */
    readonly Members: readonly IListedMember[];

    /** What marks an alpha and the kinds of bosses. */
    readonly Marks: IMemberMarks;

    /** Whether the whole group is disabled. */
    readonly IsDisabled: boolean;

    /** The settings of the randomizer. */
    readonly Randomizer: IRandomizerCommands;

    /** The pictures of the icons. */
    readonly Icons: IIconPictures;

    /** The texts of the UI. */
    readonly Texts: Texts;
}

/** Draws the list, which follows the changes of its own group and of the areas that stay as they are in the game. */
function DrawMemberList(properties: IMemberListProperties): ReactNode {
    const { Group: group, IsDisabled: isDisabled, Randomizer: randomizer } = properties;
    const values = useStore(randomizer.State, state => state.Values);
    const changedNames = useStore(randomizer.State, state => state.ChangedMembers[group]);
    const changed = useMemo(() => new Set(changedNames), [changedNames]);
    const keptAreas = useMemo(() => KeptAreas(RandomizerSettings, values), [values]);
    const [visible] = useState(() => new VisibleParts());
    const onSwitch = useCallback((name: string, isOn: boolean) => {
        randomizer.ChangeMember({ Group: group, Name: name, IsOn: isOn });
    }, [randomizer, group]);
    return <TileGrid>
        {properties.Members.map(member => <li key={member.Name}>
            <MemberTile Member={member} Kind={properties.Kind} Marks={properties.Marks}
                IsOn={IsMemberOn(values[group] === true, changed, member.Name)} IsGroupDisabled={isDisabled}
                Keeper={keptAreas.get(member.Name) ?? null} Icons={properties.Icons} Visible={visible}
                Texts={properties.Texts} OnSwitch={onSwitch} />
        </li>)}
    </TileGrid>;
}

/**
 * The members of a group, each with a tile that turns it on or off. React draws the list anew only when one of its
 * properties changes or one of the settings that it follows.
 */
export const MemberList: (properties: IMemberListProperties) => ReactNode = memo(DrawMemberList);