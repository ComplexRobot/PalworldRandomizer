import type { ReactNode } from "react";
import { useStore } from "zustand";
import { IsLoadingGame } from "../GameFiles/FileRules.ts";
import type { IGameFilesCommands } from "../GameFiles/IGameFilesCommands.ts";
import { TextOf, type Texts } from "../Texts/Texts.ts";
import type { MemberKind } from "./MemberKind.ts";
import { MemberTextNames } from "./MemberTexts.ts";

/** What the note shows and does while the host takes game files. */
interface IFilesNoteProperties {
    /** What the user could choose with the game files. */
    readonly Kind: MemberKind;

    /** The game files of the window. */
    readonly Files: IGameFilesCommands;

    /** The texts of the UI. */
    readonly Texts: Texts;

    /** Opens the place where the app takes the game files. */
    readonly OnOpenSetup: () => void;
}

/** What the note shows and does. Without game files of the host, it has no button. */
interface IGameNoteProperties extends Omit<IFilesNoteProperties, "Files"> {
    /** The game files of the window, or null when the host offers none. */
    readonly Files: IGameFilesCommands | null;
}

/**
 * The note that the app is loading the game files, or that it needs them, with a button that leads to their boxes. A
 * screen reader tells the change from one to the other.
 */
function FilesNote(properties: IFilesNoteProperties): ReactNode {
    const { Files: files, Texts: texts } = properties;
    const isLoading = useStore(files.State, IsLoadingGame) && files.Offers.Tests;
    return <div className="game-note" data-is-loading={isLoading}>
        <p role="status">
            {TextOf(texts, isLoading ? "GameLoadingText" : MemberTextNames(properties.Kind).MissingGame)}
        </p>
        {!isLoading && <button type="button" className="flat-button framed-button" onClick={properties.OnOpenSetup}>
            {TextOf(texts, "OpenSetupName")}
        </button>}
    </div>;
}

/** The note in the place of the search box while no game is loaded, which says why the single choices are missing. */
export function GameNote(properties: IGameNoteProperties): ReactNode {
    const { Kind: kind, Files: files, Texts: texts } = properties;
    return files === null
        ? <div className="game-note"><p>{TextOf(texts, MemberTextNames(kind).MissingGame)}</p></div>
        : <FilesNote {...properties} Files={files} />;
}