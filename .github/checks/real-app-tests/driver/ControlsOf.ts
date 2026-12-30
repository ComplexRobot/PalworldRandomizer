import type { IDesktopSystem } from "./IDesktopSystem.ts";
import type { IWindowControls } from "./IWindowControls.ts";

/** A system on which the driver works the dialogs and the window without input. */
interface IControlledSystem extends IDesktopSystem {
    /** What does that. */
    readonly Controls: IWindowControls;
}

/** Whether the system is such a one. */
function HasControls(system: IDesktopSystem): system is IControlledSystem {
    return "Controls" in system;
}

/** What works the dialogs and the window of the app. Fails on macOS, where the driver has only input for that. */
export function ControlsOf(system: IDesktopSystem): IWindowControls {
    if (!HasControls(system)) {
        throw new Error("The check runs only on Windows and Linux.");
    }

    return system.Controls;
}