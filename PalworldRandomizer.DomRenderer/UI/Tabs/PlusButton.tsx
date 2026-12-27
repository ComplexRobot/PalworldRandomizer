import type { ReactNode } from "react";
import { useStore } from "zustand";
import type { IGameFilesCommands } from "../GameFiles/IGameFilesCommands.ts";
import { PressButton } from "../Shared/PressButton.tsx";
import { SymbolText } from "../Shared/SymbolText.tsx";
import { TextOf, type Texts } from "../Texts/Texts.ts";
import type { ITabCommands } from "./ITabCommands.ts";
import { PlusElementId } from "./TabElementId.ts";

/** What the plus shows and does. */
interface IPlusButtonProperties {
    /** The tabs of the window. */
    readonly Tabs: Pick<ITabCommands, "Add">;

    /** The game files of the window, or null when the host offers none. */
    readonly GameFiles: IGameFilesCommands | null;

    /** The texts of the UI. */
    readonly Texts: Texts;
}

/** What the plus shows and does in the strip, highlighted or not. */
interface IPlusProperties {
    /** Whether the plus is highlighted, because a new tab is what the user needs next. */
    readonly IsNext: boolean;

    /** Opens a new tab. */
    readonly OnPress: () => void;

    /** The texts of the UI. */
    readonly Texts: Texts;
}

/** The plus. */
function Plus(properties: IPlusProperties): ReactNode {
    return <PressButton id={PlusElementId} className="strip-button" data-next={properties.IsNext}
        aria-label={TextOf(properties.Texts, "NewTabButtonName")} OnPress={properties.OnPress}>
        <SymbolText Name="Add" />
    </PressButton>;
}

/** What the plus of a host with game files shows and does. */
interface IGuidingPlusProperties extends Omit<IPlusProperties, "IsNext"> {
    /** The game files of the window. */
    readonly GameFiles: IGameFilesCommands;
}

/**
 * The plus that is highlighted after game files that the user chose have passed, until a press of it or a test that
 * fails.
 */
function GuidingPlus(properties: IGuidingPlusProperties): ReactNode {
    const { GameFiles: files, OnPress: onPress } = properties;
    const isNext = useStore(files.State, state => state.IsNewTabNext);
    return <Plus IsNext={isNext} Texts={properties.Texts} OnPress={() => {
        files.EndNewTabHint();
        onPress();
    }} />;
}

/** The plus at the end of the tabs, which opens a new tab. */
export function PlusButton(properties: IPlusButtonProperties): ReactNode {
    const { Tabs: tabs, GameFiles: files, Texts: texts } = properties;

    /** Opens a new tab. */
    function Add(): void {
        tabs.Add();
    }

    return files === null ? <Plus IsNext={false} Texts={texts} OnPress={Add} />
        : <GuidingPlus GameFiles={files} Texts={texts} OnPress={Add} />;
}