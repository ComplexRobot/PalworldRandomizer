import type { IWindowState } from "./IWindowState.ts";

/** The words for what holds for the window. */
function FlagsOf(state: IWindowState): readonly string[] {
    const flags: readonly (readonly [boolean | null, string])[] = [
        [!state.IsVisible, "hidden"], [state.IsActive, "in front"], [state.IsMaximized, "maximized"],
        [state.IsMinimized, "minimized"], [state.IsMouseHeld, "mouse held"], [state.IsDragged, "dragged by the system"],
        [state.IsHung, "hung, as Windows says"], [!state.IsPageInPlace, "page beside the splash"],
    ];
    return flags.filter(([holds]) => holds === true).map(([, word]) => word);
}

/** The state of the windows in the few words that the text of a failure needs. */
export function StateInWords(state: IWindowState): string {
    const place = `${String(state.Width)}x${String(state.Height)} at ${String(state.Left)}, ${String(state.Top)}`;
    const popUps = state.PopUpCount === 0 ? [] : [`${String(state.PopUpCount)} open lists`];
    const dialogs = state.Dialogs.map(dialog => `dialog ${JSON.stringify(dialog)}`);
    return [place, ...FlagsOf(state), ...popUps, ...dialogs].join("; ");
}