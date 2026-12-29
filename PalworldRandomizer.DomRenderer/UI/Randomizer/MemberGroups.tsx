import { type ReactNode, useDeferredValue, useMemo, useState } from "react";
import { useStore } from "zustand";
import type { IPageServices } from "../Pages/IPageServices.ts";
import { DescriptionLinkWords } from "../Settings/DescriptionLinkWords.ts";
import { MemberGroup } from "../Settings/MemberGroup.tsx";
import { SearchBox } from "../Shared/SearchBox.tsx";
import { TextOf, type Texts } from "../Texts/Texts.ts";
import { DisabledNow, GroupStateOf } from "./GroupState.ts";
import { GameNote } from "./GameNote.tsx";
import { FirstGroupsView, IsGroupOpen, IsSearching, WithGroupOpen, WithSearch } from "./GroupsView.ts";
import { ListedMembersOf, MatchingMembers } from "./ListedMembers.ts";
import type { MemberKind } from "./MemberKind.ts";
import { MemberList } from "./MemberList.tsx";
import { MemberTextNames } from "./MemberTexts.ts";
import type { RandomizerCategory } from "./RandomizerCategory.ts";
import { RandomizerSettings, SettingsOf } from "./RandomizerSettings.ts";
import { RowDescription, RowName, RowWarning } from "./SettingTexts.ts";

/** What the groups of a category show and act on. */
interface IMemberGroupsProperties {
    /** The category. */
    readonly Category: RandomizerCategory;

    /** What the members of its groups are. */
    readonly Kind: MemberKind;

    /** What the pages of all tabs show and change together. */
    readonly Services: IPageServices;

    /** The texts of the UI. */
    readonly Texts: Texts;

    /** Opens the category Setup, which takes the game files. */
    readonly OnOpenSetup: () => void;
}

/**
 * The groups of a category, each with the list of its members once the game is loaded, under a box that searches all
 * lists. A search shows only the groups with a match, open, and only their members that match. Before the game is
 * loaded, a note stands in the place of the box. The lists follow a typed text a little later than the box, so that
 * long ones do not hold up the typing.
 */
export function MemberGroups(properties: IMemberGroupsProperties): ReactNode {
    const { Kind: kind, Services: services, Texts: texts } = properties;
    const { Randomizer: randomizer } = services;
    const state = useStore(randomizer.State);
    const lists = useStore(randomizer.Lists);
    const members = useStore(randomizer.Members);
    const { Language: code } = useStore(services.Settings.State);
    const [view, setView] = useState(FirstGroupsView);
    const searchText = useDeferredValue(view.SearchText);
    const listed = useMemo(() => lists === null ? null : ListedMembersOf(kind, lists, code), [kind, lists, code]);
    const matching = useMemo(() => listed === null ? null : MatchingMembers(listed, searchText), [listed, searchText]);
    const disabled = DisabledNow(RandomizerSettings, state, members);
    const shown = SettingsOf(properties.Category).filter(({ Name: group }) =>
        matching === null || !IsSearching(searchText) || matching.has(group));
    return <>
        {matching === null
            ? <GameNote Kind={kind} Files={services.GameFiles} Texts={texts} OnOpenSetup={properties.OnOpenSetup} />
            : <SearchBox Hint={TextOf(texts, MemberTextNames(kind).SearchHint)} Text={view.SearchText}
                ClearLabel={TextOf(texts, "ClearSearchName")} OnSearch={text => {
                    setView(before => WithSearch(before, text));
                }} />}
        <div className="setting-rows" data-members={kind}>
            {shown.map(({ Name: group }) => <MemberGroup key={group} Label={RowName(group, texts)}
                Description={RowDescription(group, texts)} Warning={RowWarning(group, texts)}
                LinkWords={DescriptionLinkWords(texts)} IsDisabled={disabled.has(group)}
                State={GroupStateOf(RandomizerSettings, state, members, group)}
                OnSwitch={() => {
                    randomizer.SwitchGroup(group);
                }}
                IsOpen={IsGroupOpen(view, searchText, group)} OnOpen={isOpen => {
                    setView(before => WithGroupOpen(before, group, isOpen));
                }}>
                {matching?.has(group) === true ? <MemberList Group={group} Kind={kind}
                    Members={matching.get(group) ?? []} IsDisabled={disabled.has(group)} Services={services}
                    Texts={texts} /> : null}
            </MemberGroup>)}
        </div>
        <p className="no-matches" role="status">
            {shown.length === 0 && TextOf(texts, MemberTextNames(kind).NoMatch)}
        </p>
    </>;
}