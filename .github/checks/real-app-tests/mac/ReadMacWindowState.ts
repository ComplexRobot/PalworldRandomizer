import { FieldsOf, ValueOf } from "../../../../PalworldRandomizer.DomRenderer/Renderer/MessageFields.ts";
import { IsPair, IsYesOrNo, ReadWindowState } from "../driver/ReadWindowState.ts";
import type { IMacWindowState } from "./IMacWindowState.ts";

/** Whether the value is a point or null. */
function IsPointOrNull(value: unknown): value is readonly [number, number] | null {
    return value === null || IsPair(value);
}

/** The state in the value. Throws for one with a missing or a wrong field. */
export function ReadMacWindowState(value: unknown): IMacWindowState {
    const fields = FieldsOf(value);
    return {
        ...ReadWindowState(value),
        IsFullScreen: ValueOf(fields, "IsFullScreen", IsYesOrNo), IsOnTop: ValueOf(fields, "IsOnTop", IsYesOrNo),
        HasPathBox: ValueOf(fields, "HasPathBox", IsYesOrNo),
        CloseButton: ValueOf(fields, "CloseButton", IsPointOrNull),
        ZoomButton: ValueOf(fields, "ZoomButton", IsPointOrNull),
    };
}