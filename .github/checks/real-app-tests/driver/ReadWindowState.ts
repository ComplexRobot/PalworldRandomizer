import {
    FieldsOf, IsNumber, IsText, IsTextOrNull, ValueOf,
} from "../../../../PalworldRandomizer.DomRenderer/Renderer/MessageFields.ts";
import type { IDialog } from "./IDialog.ts";
import type { IWindowState } from "./IWindowState.ts";

/** Whether the value is true or false. */
export function IsYesOrNo(value: unknown): value is boolean {
    return typeof value === "boolean";
}

/** Whether the value is true, false or null. */
function IsYesNoOrNull(value: unknown): value is boolean | null {
    return value === null || IsYesOrNo(value);
}

/** Whether the value is a list. */
function IsList(value: unknown): value is readonly unknown[] {
    return Array.isArray(value);
}

/** Whether the value is a list of texts. */
function IsTextList(value: unknown): value is readonly string[] {
    return IsList(value) && value.every(IsText);
}

/** Whether the value is a pair of numbers. */
export function IsPair(value: unknown): value is readonly [number, number] {
    return IsList(value) && value.length === 2 && value.every(IsNumber);
}

/** The dialog in the value. */
function ReadDialog(value: unknown): IDialog {
    const fields = FieldsOf(value);
    return {
        Title: ValueOf(fields, "Title", IsText), Text: ValueOf(fields, "Text", IsText),
        Buttons: ValueOf(fields, "Buttons", IsTextList), HasKeys: ValueOf(fields, "HasKeys", IsYesOrNo),
        Types: ValueOf(fields, "Types", IsTextList), Folder: ValueOf(fields, "Folder", IsTextOrNull),
        File: ValueOf(fields, "File", IsTextOrNull),
    };
}

/** The state in the value. Throws for one with a missing or a wrong field. */
export function ReadWindowState(value: unknown): IWindowState {
    const fields = FieldsOf(value);
    return {
        Left: ValueOf(fields, "Left", IsNumber), Top: ValueOf(fields, "Top", IsNumber),
        Width: ValueOf(fields, "Width", IsNumber), Height: ValueOf(fields, "Height", IsNumber),
        Title: ValueOf(fields, "Title", IsText), IsVisible: ValueOf(fields, "IsVisible", IsYesOrNo),
        IsActive: ValueOf(fields, "IsActive", IsYesOrNo), IsMaximized: ValueOf(fields, "IsMaximized", IsYesOrNo),
        IsMinimized: ValueOf(fields, "IsMinimized", IsYesOrNo), IsMouseHeld: ValueOf(fields, "IsMouseHeld", IsYesOrNo),
        IsDragged: ValueOf(fields, "IsDragged", IsYesNoOrNull), IsHung: ValueOf(fields, "IsHung", IsYesNoOrNull),
        ..."LeastSize" in fields ? { LeastSize: ValueOf(fields, "LeastSize", IsPair) } : {},
        IsPageInPlace: ValueOf(fields, "IsPageInPlace", IsYesOrNo), PopUpCount: ValueOf(fields, "PopUpCount", IsNumber),
        Dialogs: ValueOf(fields, "Dialogs", IsList).map(ReadDialog),
    };
}