import { type ReactNode } from "react";
import { createRoot } from "react-dom/client";
import { Mark, StartProbe, WaitForUse } from "../Shared/Probe.ts";
import { TitleRow } from "./TitleRow.tsx";

/** Shows the page around the dock. */
export function Start(dock: ReactNode): void {
    const root = document.getElementById("root");

    if (root === null) {
        throw new Error("The page has no element for the UI.");
    }

    StartProbe();
    createRoot(root).render(<><TitleRow /><main data-dock="">{dock}</main></>);
    Mark("rendered");
    WaitForUse();
}
