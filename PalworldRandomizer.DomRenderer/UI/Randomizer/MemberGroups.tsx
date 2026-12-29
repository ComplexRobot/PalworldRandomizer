import { type ReactNode, useDeferredValue, useEffect, useMemo, useState } from "react";
import { useStore } from "zustand";
import { createStore } from "zustand/vanilla";
import { useIconName } from "../Icons/IconName.tsx";
import type { IPageServices } from "../Pages/IPageServices.ts";
import { DescriptionButtonWords } from "../Settings/DescriptionButtonWords.ts";
import { MemberGroup } from "../Settings/MemberGroup.tsx";
import { useWholeLayout } from "../Shared/WholeLayout.tsx";
import { TextOf, type Texts } from "../Texts/Texts.ts";
import { TakeGame } from "./ChangeQuery.ts";
import { useDrawnTiles } from "./DrawnTiles.tsx";
import { GameNote } from "./GameNote.tsx";
import { DisabledNow, GroupStateOf } from "./GroupState.ts";
import { FirstGroupsView, IsGroupOpen, WithGroupOpen } from "./GroupsView.ts";
import { useLoadedMembers } from "./LoadedMembers.tsx";
import type { MemberKind } from "./MemberKind.ts";
import { MemberList } from "./MemberList.tsx";
import { MarksOf } from "./MemberMarks.ts";
import { MemberTextNames } from "./MemberTexts.ts";
import { MemberTools } from "./MemberTools.tsx";
import type { RandomizerCategory } from "./RandomizerCategory.ts";
import { RandomizerSettings, SettingsOf } from "./RandomizerSettings.ts";
import { MemberGroupName, RowDescription, RowWarning } from "./SettingTexts.ts";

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
 * The groups of a category, each with the list of its members once the game is loaded, under the tools for all lists. A
 * search and filters show only the groups with a match, open, and only their members that match. Before the game is
 * loaded, a note stands in the place of the tools. The lists follow the search a little later than its box, so that
 * long ones do not hold up the typing.
 */
export function MemberGroups(properties: IMemberGroupsProperties): ReactNode {
    const { Kind: kind, Services: services, Texts: texts } = properties;
    const { Randomizer: randomizer } = services;
    const state = useStore(randomizer.State);
    const lists = useStore(randomizer.Lists);
    const members = useStore(randomizer.Members);
    const { Language: code } = useStore(services.Settings.State);
    const [viewStore] = useState(() => createStore(() => FirstGroupsView(kind)));
    const view = useStore(viewStore);
    const earlierQuery = useDeferredValue(view.Query);
    const isTyping = earlierQuery.SearchText !== view.Query.SearchText;
    const loaded = useLoadedMembers(kind, lists, code, isTyping ? earlierQuery : view.Query);
    const tiles = useDrawnTiles(loaded, view);
    const isFiltering = loaded?.IsFiltering === true;
    const words = lists?.Words.get(code);
    const alphaIcon = useIconName(services.Icons, lists?.AlphaIcon ?? null);
    const marks = useMemo(() => MarksOf(alphaIcon, words, code, texts), [alphaIcon, words, code, texts]);
    const disabled = DisabledNow(RandomizerSettings, state, members);
    const shown = SettingsOf(properties.Category).filter(({ Name: group }) => !isFiltering || loaded.Groups.has(group));
    const rows = useWholeLayout();
    useEffect(() => {
        TakeGame(viewStore, randomizer);
    });
    return <>
        {loaded === null
            ? <GameNote Kind={kind} Files={services.GameFiles} DotNet={services.DotNet} Texts={texts}
                OnOpenSetup={properties.OnOpenSetup} />
            : <MemberTools Kind={kind} View={viewStore} Loaded={loaded} Disabled={disabled} Words={words}
                Randomizer={randomizer} Icons={services.Icons} Texts={texts} />}
        <div className="setting-rows" data-members={kind} ref={rows}>
            {shown.map(({ Name: group }) => <MemberGroup key={group} Label={MemberGroupName(group, texts, lists, code)}
                Description={RowDescription(group, texts)} Warning={RowWarning(group, texts)}
                ButtonWords={DescriptionButtonWords(texts)} IsDisabled={disabled.has(group)}
                State={GroupStateOf(RandomizerSettings, state, members, group)}
                OnSwitch={() => {
                    randomizer.SwitchGroup(group);
                }}
                IsOpen={IsGroupOpen(view, isFiltering, group)} OnOpen={isOpen => {
                    viewStore.setState(before => WithGroupOpen(before, isFiltering, group, isOpen));
                }}>
                {loaded?.Groups.has(group) === true ? <MemberList Group={group} Kind={kind} Marks={marks}
                    Members={tiles.get(group) ?? []} IsDisabled={disabled.has(group)} Randomizer={randomizer}
                    Icons={services.Icons} Texts={texts} /> : null}
            </MemberGroup>)}
        </div>
        <p className="no-matches" role="status">
            {shown.length === 0 && TextOf(texts, MemberTextNames(kind).NoMatch)}
        </p>
    </>;
}