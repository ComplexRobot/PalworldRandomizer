import { useLayoutEffect, useState } from "react";
import type { DotNetState } from "../Host/DotNetState.js";
import type { IDotNetSetup } from "../Host/IDotNetSetup.js";

/**
 * How far the installation of .NET is, or null before one starts and where the host brings .NET along. The component
 * is drawn again with each state.
 */
export function useInstallation(setup: IDotNetSetup | null): DotNetState | null {
    const [state, setState] = useState<DotNetState | null>(null);
    useLayoutEffect(() => setup?.Watch(setState), [setup]);
    return state;
}