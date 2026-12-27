import { type ReactNode, useId } from "react";
import { useStore } from "zustand";
import type { GameFileName } from "../Host/GameFileName.js";
import { WarningMark } from "../PopUps/WarningMark.tsx";
import { SymbolText } from "../Shared/SymbolText.tsx";
import { TextOf, type Texts } from "../Texts/Texts.ts";
import { FileTextBox } from "./FileTextBox.tsx";
import { DiskName } from "./GameFileNames.ts";
import { NoteText, ProblemText } from "./GameFileTexts.ts";
import type { IGameFilesCommands } from "./IGameFilesCommands.ts";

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
    return <div className="game-file">
        <label className="setting-label" htmlFor={id}>{DiskName(name)}</label>
        <p className="setting-description" id={descriptionId}>{TextOf(texts, `${name}Description`)}</p>
        <div className="file-box" data-game-file={name} data-needed={box.IsNeeded} data-dragged-over={isDraggedOver}>
            <DialogButton Text={TextOf(texts, "ChooseFileButtonName")} File={name} OnClick={() => {
                files.Choose(name, properties.ShowsAllFiles);
            }}>
                <SymbolText Name="Folder" />
            </DialogButton>
            <FileTextBox Id={id} DescriptionId={descriptionId} File={box.File} IsInvalid={box.Problem !== null}
                Hint={TextOf(texts, takesPaths ? "TypeFileHint" : "DropFileHint")}
                OnType={takesPaths ? text => {
                    files.Type(name, text);
                } : null} />
            {box.Problem !== null && <WarningMark Text={ProblemText(box.Problem, name, texts)} />}
            {hasUnkept && <DialogButton Text={TextOf(texts, "ChooseUnkeptFileButtonName")} File={name} OnClick={() => {
                files.ChooseUnkept(name);
            }} />}
        </div>
        <p className="file-note">{NoteText(box, name, texts)}</p>
    </div>;
}