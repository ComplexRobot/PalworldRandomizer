import type { ReactNode } from "react";
import { useStore } from "zustand";
import { useInstallation } from "../DotNet/Installation.tsx";
import { IsLoadingGame } from "../GameFiles/FileRules.ts";
import type { IGameFilesCommands } from "../GameFiles/IGameFilesCommands.ts";
import type { IDotNetSetup } from "../Host/IDotNetSetup.js";
import { TextOf, type Texts } from "../Texts/Texts.ts";
import type { MemberKind } from "./MemberKind.ts";
import { MemberTextNames } from "./MemberTexts.ts";

/** What the note shows and does while the host takes game files. */
interface IFilesNoteProperties {
    /** What the user could choose with the game files. */
    readonly Kind: MemberKind;

    /** The game files of the window. */
    readonly Files: IGameFilesCommands;

    /** The installation of .NET, or null where the host brings .NET along. */
    readonly DotNet: IDotNetSetup | null;

    /** The texts of the UI. */
    readonly Texts: Texts;

    /** Opens Setup, where the app takes the game files and offers another try to install .NET. */
    readonly OnOpenSetup: () => void;
}

/** What the note shows and does. Without game files of the host, it has no button. */
interface IGameNoteProperties extends Omit<IFilesNoteProperties, "Files"> {
    /** The game files of the window, or null when the host offers none. */
    readonly Files: IGameFilesCommands | null;
}

/**
 * The note that the app is loading the game files, that it cannot do so because .NET could not be installed, or that it
 * needs the files. Unless the app is loading them, a button leads to Setup. A screen reader tells each change of the
 * text.
 */
function FilesNote(properties: IFilesNoteProperties): ReactNode {
    const { Files: files, Texts: texts } = properties;
    const hasFiles = useStore(files.State, IsLoadingGame) && files.Offers.Tests;
    const lacksDotNet = useInstallation(properties.DotNet)?.Kind === "Failed";
    const isLoading = hasFiles && !lacksDotNet;
    const [text, buttonText] = hasFiles ? ["GameWithoutDotNetText", "OpenSetupName"]
        : [MemberTextNames(properties.Kind).MissingGame, "ChooseGameFilesName"];
    return <div className="game-note" data-is-loading={isLoading}>
        <p role="status">{TextOf(texts, isLoading ? "GameLoadingText" : text)}</p>
        {!isLoading && <button type="button" className="flat-button framed-button" onClick={properties.OnOpenSetup}>
            {TextOf(texts, buttonText)}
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