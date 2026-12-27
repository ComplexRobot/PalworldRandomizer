import { type ReactNode, useId } from "react";
import { useStore } from "zustand";
import type { GameFileName } from "../Host/GameFileName.js";
import { WarningMark } from "../PopUps/WarningMark.tsx";
import { SymbolText } from "../Shared/SymbolText.tsx";
import { TextOf, type Texts } from "../Texts/Texts.ts";
import { FileTextBox } from "./FileTextBox.tsx";
import { DiskName } from "./GameFileNames.ts";
import { NoteText, ProblemText } from "./GameFileTexts.ts";
import type { IFileBox } from "./IFileBox.ts";
import type { IGameFilesCommands } from "./IGameFilesCommands.ts";
import { NextControl, usePassingFocus } from "./PassingFocus.tsx";

/** What the box of a game file shows and does. */
interface IGameFileBoxProperties {
    /** The name of the file. */
    readonly Name: GameFileName;

    /** The game files of the window. */
    readonly Files: IGameFilesCommands;

    /** Whether the dialog shows all files, and not only those of the type. */
    readonly ShowsAllFiles: boolean;

    /** The texts of the UI. */
    readonly Texts: Texts;
}

/** What the warning beside a box shows and acts on. */
interface IFileWarningProperties extends Pick<IGameFileBoxProperties, "Name" | "Files"> {
    /** Why the app cannot open the file. */
    readonly Text: string;
}

/** What the note below a box shows. */
interface IFileNoteProperties extends Pick<IGameFileBoxProperties, "Name" | "Texts"> {
    /** The id of the note, by which the text box names it. */
    readonly Id: string;

    /** The box. */
    readonly Box: IFileBox;
}

/** What a button that opens a dialog for the file shows and does. */
interface IDialogButtonProperties {
    /** The symbol that the button shows before its text, if any. */
    readonly children?: ReactNode;

    /** What the button does, which it shows. */
    readonly Text: string;

    /** The name of the file. */
    readonly File: GameFileName;

    /** Opens the dialog. */
    readonly OnClick: () => void;
}

/**
 * A button that opens a dialog for the file. A screen reader tells its text and then the file. The button holds both as
 * one text, because WebKitGTK can leave the file out of a name that refers to the button itself and to the label.
 */
function DialogButton(properties: IDialogButtonProperties): ReactNode {
    const { Text: text } = properties;
    return <button type="button" className="flat-button framed-button"
        aria-label={`${text} ${DiskName(properties.File)}`} onClick={properties.OnClick}>
        {properties.children}
        {text}
    </button>;
}

/**
 * The warning beside the box of a file that the app cannot open. When it goes with the focus, because the app can open
 * the file now, the next control of the page gets the focus.
 */
function FileWarning(properties: IFileWarningProperties): ReactNode {
    const { Name: name, Files: files } = properties;
    const place = usePassingFocus<HTMLDivElement>(() => files.State.getState().Boxes[name].Problem === null,
        NextControl);
    return <div ref={place}>
        <WarningMark Text={properties.Text} />
    </div>;
}

/**
 * The note below the box of a file, which a screen reader tells at each change and at the text box. It also tells the
 * screen reader why the app cannot open the file, which the page shows in the message of the warning. That text goes
 * while the app looks at the file, so that the screen reader tells the same reason again for another file.
 */
function FileNote(properties: IFileNoteProperties): ReactNode {
    const { Name: name, Box: box, Texts: texts } = properties;
    const note = NoteText(box, name, texts);
    const reason = box.Problem === null || box.IsLooking ? null : ProblemText(box.Problem, name, texts);
    return <p className="file-note" id={properties.Id} aria-live="polite">
        {reason !== null && reason !== note && <span className="spoken-reason">{reason}</span>}
        {note !== null && <span className="shown-note">{note}</span>}
    </p>;
}

/**
 * The box of a game file under its name: the button for the dialog, the text of the file, and a warning when the app
 * cannot open the file. The button comes first, because the toasts at the right of the window would cover it at the end
 * of the row. The user can drop files on the box, which BoxAt.ts finds by its attribute.
 */
export function GameFileBox(properties: IGameFileBoxProperties): ReactNode {
    const { Name: name, Files: files, Texts: texts } = properties;
    const { TypedPaths: takesPaths, UnkeptFiles: hasUnkept } = files.Offers;
    const box = useStore(files.State, state => state.Boxes[name]);
    const isDraggedOver = useStore(files.State, state => state.DraggedOver === name);
    const id = useId();
    const descriptionId = `${id}description`;
    const noteId = `${id}note`;
    return <div className="game-file">
        <label className="setting-label" htmlFor={id}>{DiskName(name)}</label>
        <p className="setting-description" id={descriptionId}>{TextOf(texts, `${name}Description`)}</p>
        <div className="file-box" data-game-file={name} data-needed={box.IsNeeded} data-dragged-over={isDraggedOver}>
            <DialogButton Text={TextOf(texts, "ChooseFileButtonName")} File={name} OnClick={() => {
                files.Choose(name, properties.ShowsAllFiles);
            }}>
                <SymbolText Name="Folder" />
            </DialogButton>
            <div className="file-text">
                <FileTextBox Id={id} DescriptionIds={`${descriptionId} ${noteId}`} File={box.File}
                    IsInvalid={box.Problem !== null}
                    Hint={TextOf(texts, takesPaths ? "TypeFileHint" : "DropFileHint")}
                    OnType={takesPaths ? text => {
                        files.Type(name, text);
                    } : null} />
                {box.Problem !== null && <FileWarning Name={name} Files={files}
                    Text={ProblemText(box.Problem, name, texts)} />}
            </div>
            {hasUnkept && <DialogButton Text={TextOf(texts, "ChooseUnkeptFileButtonName")} File={name} OnClick={() => {
                files.ChooseUnkept(name);
            }} />}
        </div>
        <FileNote Id={noteId} Name={name} Box={box} Texts={texts} />
    </div>;
}