import { type ReactNode, useState } from "react";
import { useStore } from "zustand";
import { SetupSection } from "../Setup/SetupSection.tsx";
import { TextOf, type Texts } from "../Texts/Texts.ts";
import { HasBothFiles, NeedsPermission } from "./FileRules.ts";
import { FramedButton } from "./FramedButton.tsx";
import { GameFileBox } from "./GameFileBox.tsx";
import { GameFileNames } from "./GameFileNames.ts";
import { StatusText } from "./GameFileTexts.ts";
import type { IGameFilesCommands } from "./IGameFilesCommands.ts";
import { usePassingFocus } from "./PassingFocus.tsx";

/** What the section with the game files shows and acts on. */
interface IGameFilesSectionProperties {
    /** The game files of the window. */
    readonly Files: IGameFilesCommands;

    /** The texts of the UI. */
    readonly Texts: Texts;
}

/** The button after the one given, or null when that one is disabled or missing. */
function NextButton(button: HTMLElement): HTMLElement | null {
    const next = button.nextElementSibling;
    return next instanceof HTMLButtonElement && !next.disabled ? next : null;
}

/**
 * The button that has the browser ask for the permission to read the files. When it goes with the focus, because no
 * file waits for the permission any more, the focus moves on to the button after it or to the page.
 */
function AskButton(properties: IGameFilesSectionProperties): ReactNode {
    const { Files: files, Texts: texts } = properties;
    const button = usePassingFocus<HTMLButtonElement>(() => !NeedsPermission(files.State.getState().Boxes), NextButton);
    return <FramedButton ref={button} onClick={() => {
        files.AskPermission();
    }}>{TextOf(texts, "AskPermissionButtonName")}</FramedButton>;
}

/**
 * How far the test of the files is, which a screen reader tells at each change, and the buttons that ask for the
 * permission to read them and that test them again.
 */
function FilesStatus(properties: IGameFilesSectionProperties): ReactNode {
    const { Files: files, Texts: texts } = properties;
    const state = useStore(files.State);
    return <div className="files-status">
        {files.Offers.Tests && <p role="status">{StatusText(state, texts)}</p>}
        {NeedsPermission(state.Boxes) && <AskButton {...properties} />}
        {files.Offers.Tests && <FramedButton disabled={!HasBothFiles(state.Boxes)} onClick={() => {
            files.Test();
        }}>{TextOf(texts, "TestFilesButtonName")}</FramedButton>}
    </div>;
}

/** The section of Setup in which the user chooses the two game files and sees whether they work. */
export function GameFilesSection(properties: IGameFilesSectionProperties): ReactNode {
    const { Files: files, Texts: texts } = properties;
    const { AllFilesSwitch: hasSwitch, UnkeptFiles: hasUnkept } = files.Offers;
    const [showsAllFiles, setShowsAllFiles] = useState(false);
    return <SetupSection Name={TextOf(texts, "GameFilesSectionName")}>
        {GameFileNames.map(name => <GameFileBox key={name} Name={name} Files={files} ShowsAllFiles={showsAllFiles}
            Texts={texts} />)}
        {hasUnkept && <p className="setting-description">{TextOf(texts, "UnkeptFilesText")}</p>}
        {hasSwitch && <label className="all-files-switch">
            <input type="checkbox" checked={showsAllFiles} onChange={event => {
                setShowsAllFiles(event.target.checked);
            }} />
            {TextOf(texts, "ShowAllFilesSwitchName")}
        </label>}
        <FilesStatus {...properties} />
    </SetupSection>;
}