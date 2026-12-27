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
    /** What the button shows. */
    readonly children: ReactNode;

    /** The id of the label of the file, whose name follows that of the button. */
    readonly LabelId: string;

    /** Opens the dialog. */
    readonly OnClick: () => void;
}

/** A button that opens a dialog for the file. */
function DialogButton(properties: IDialogButtonProperties): ReactNode {
    const id = useId();
    return <button type="button" id={id} className="flat-button framed-button"
        aria-labelledby={`${id} ${properties.LabelId}`} onClick={properties.OnClick}>
        {properties.children}
    </button>;
}

/**
 * The box of a game file under its name: the text of the file, a warning when the app cannot open the file, and the
 * button for the dialog. The user can drop files on the box, which BoxAt.ts finds by its attribute.
 */
export function GameFileBox(properties: IGameFileBoxProperties): ReactNode {
    const { Name: name, Files: files, Texts: texts } = properties;
    const { TypedPaths: takesPaths, UnkeptFiles: hasUnkept } = files.Offers;
    const box = useStore(files.State, state => state.Boxes[name]);
    const isDraggedOver = useStore(files.State, state => state.DraggedOver === name);
    const id = useId();
    const labelId = `${id}label`;
    const descriptionId = `${id}description`;
    return <div className="game-file">
        <label className="setting-label" id={labelId} htmlFor={id}>{DiskName(name)}</label>
        <p className="setting-description" id={descriptionId}>{TextOf(texts, `${name}Description`)}</p>
        <div className="file-box" data-game-file={name} data-needed={box.IsNeeded} data-dragged-over={isDraggedOver}>
            <FileTextBox Id={id} DescriptionId={descriptionId} File={box.File} IsInvalid={box.Problem !== null}
                Hint={TextOf(texts, takesPaths ? "TypeFileHint" : "DropFileHint")}
                OnType={takesPaths ? text => {
                    files.Type(name, text);
                } : null} />
            {box.Problem !== null && <WarningMark Text={ProblemText(box.Problem, name, texts)} />}
            <DialogButton LabelId={labelId} OnClick={() => {
                files.Choose(name, properties.ShowsAllFiles);
            }}>
                <SymbolText Name="Folder" />
                {TextOf(texts, "ChooseFileButtonName")}
            </DialogButton>
            {hasUnkept && <DialogButton LabelId={labelId} OnClick={() => {
                files.ChooseUnkept(name);
            }}>
                {TextOf(texts, "ChooseUnkeptFileButtonName")}
            </DialogButton>}
        </div>
        <p className="file-note">{NoteText(box, name, texts)}</p>
    </div>;
}