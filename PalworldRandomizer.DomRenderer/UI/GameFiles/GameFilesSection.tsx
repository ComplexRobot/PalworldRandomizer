import { type ReactNode, useId } from "react";
import { useStore } from "zustand";
import type { SettingsLayout } from "../Settings/SettingsLayout.ts";
import { TextOf, type Texts } from "../Texts/Texts.ts";
import { HasBothFiles, NamesWithoutPermission } from "./FileRules.ts";
import { GameFileBox } from "./GameFileBox.tsx";
import { GameFileNames } from "./GameFileNames.ts";
import { StatusText } from "./GameFileTexts.ts";
import type { IGameFilesCommands } from "./IGameFilesCommands.ts";
import { usePassingFocus } from "./PassingFocus.tsx";

/** What the status of the game files shows and acts on. */
interface IFilesStatusProperties {
    /** The game files of the window. */
    readonly Files: IGameFilesCommands;

    /** The texts of the UI. */
    readonly Texts: Texts;
}

/** What the section with the game files shows and acts on. */
interface IGameFilesSectionProperties extends IFilesStatusProperties {
    /** What the tab remembers of the Settings page. */
    readonly Layout: SettingsLayout;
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
function AskButton(properties: IFilesStatusProperties): ReactNode {
    const { Files: files, Texts: texts } = properties;
    const button = usePassingFocus<HTMLButtonElement>(
        () => NamesWithoutPermission(files.State.getState().Boxes).length === 0, NextButton);
    return <button type="button" className="flat-button framed-button" ref={button} onClick={() => {
        files.AskPermission();
    }}>{TextOf(texts, "AskPermissionButtonName")}</button>;
}

/**
 * How far the test of the files is, which a screen reader tells at each change, and the buttons that ask for the
 * permission to read them and that test them again.
 */
function FilesStatus(properties: IFilesStatusProperties): ReactNode {
    const { Files: files, Texts: texts } = properties;
    const state = useStore(files.State);
    const needsPermission = NamesWithoutPermission(state.Boxes).length !== 0;
    return <div className="files-status">
        {files.Offers.Tests && <p role="status">{StatusText(state, texts)}</p>}
        {needsPermission && <AskButton {...properties} />}
        {files.Offers.Tests && <button type="button" className="flat-button framed-button"
            disabled={!HasBothFiles(state.Boxes)} onClick={() => {
                files.Test();
            }}>{TextOf(texts, "TestFilesButtonName")}</button>}
    </div>;
}

/** The section of Setup in which the user chooses the two game files and sees whether they work. */
export function GameFilesSection(properties: IGameFilesSectionProperties): ReactNode {
    const { Files: files, Layout: layout, Texts: texts } = properties;
    const { AllFilesSwitch: hasSwitch, UnkeptFiles: hasUnkept } = files.Offers;
    const showsAllFiles = useStore(layout, shown => shown.ShowsAllFiles);
    const titleId = useId();
    return <section className="setup-section" aria-labelledby={titleId}>
        <h2 id={titleId}>{TextOf(texts, "GameFilesSectionName")}</h2>
        {GameFileNames.map(name => <GameFileBox key={name} Name={name} Files={files} ShowsAllFiles={showsAllFiles}
            Texts={texts} />)}
        {hasUnkept && <p className="setting-description">{TextOf(texts, "UnkeptFilesText")}</p>}
        {hasSwitch && <label className="all-files-switch">
            <input type="checkbox" checked={showsAllFiles} onChange={event => {
                layout.setState({ ShowsAllFiles: event.target.checked });
            }} />
            {TextOf(texts, "ShowAllFilesSwitchName")}
        </label>}
        <FilesStatus Files={files} Texts={texts} />
    </section>;
}