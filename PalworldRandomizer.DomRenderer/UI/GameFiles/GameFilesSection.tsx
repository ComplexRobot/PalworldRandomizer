import { type ReactNode, useId, useLayoutEffect, useRef, useState } from "react";
import { useStore } from "zustand";
import { TextOf, type Texts } from "../Texts/Texts.ts";
import { HasBothFiles, NamesWithoutPermission } from "./FileRules.ts";
import { GameFileBox } from "./GameFileBox.tsx";
import { GameFileNames } from "./GameFileNames.ts";
import { StatusText } from "./GameFileTexts.ts";
import type { IGameFilesCommands } from "./IGameFilesCommands.ts";

/** What the section with the game files shows and acts on. */
interface IGameFilesSectionProperties {
    /** The game files of the window. */
    readonly Files: IGameFilesCommands;

    /** The texts of the UI. */
    readonly Texts: Texts;
}

/** The selector of the page around the section, which can take the focus itself. */
const _page = "[role=tabpanel]";

/**
 * Moves the focus from the button to the one after it, or to the page when that one is disabled or missing. The focus
 * shows there if it shows on the button.
 */
function PassFocusOn(button: HTMLElement): void {
    const next = button.nextElementSibling;
    const target = next instanceof HTMLButtonElement && !next.disabled ? next : button.closest<HTMLElement>(_page);
    target?.focus({ preventScroll: true, focusVisible: button.matches(":focus-visible") });
}

/**
 * The button that has the browser ask for the permission to read the files. When it goes with the focus, because no
 * file waits for the permission any more, the focus moves on. In a tab that is only hidden it stays.
 */
function AskButton(properties: IGameFilesSectionProperties): ReactNode {
    const { Files: files, Texts: texts } = properties;
    const button = useRef<HTMLButtonElement>(null);
    useLayoutEffect(() => {
        const shown = button.current;
        return () => {
            const isOver = NamesWithoutPermission(files.State.getState().Boxes).length === 0;

            if (isOver && shown !== null && document.activeElement === shown) {
                PassFocusOn(shown);
            }
        };
    }, [files]);
    return <button type="button" className="flat-button framed-button" ref={button} onClick={() => {
        files.AskPermission();
    }}>{TextOf(texts, "AskPermissionButtonName")}</button>;
}

/**
 * How far the test of the files is, which a screen reader tells at each change, and the buttons that ask for the
 * permission to read them and that test them again.
 */
function FilesStatus(properties: IGameFilesSectionProperties): ReactNode {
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
    const { Files: files, Texts: texts } = properties;
    const { AllFilesSwitch: hasSwitch, UnkeptFiles: hasUnkept } = files.Offers;
    const [showsAllFiles, setShowsAllFiles] = useState(false);
    const titleId = useId();
    return <section className="setup-section" aria-labelledby={titleId}>
        <h2 id={titleId}>{TextOf(texts, "GameFilesSectionName")}</h2>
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
    </section>;
}