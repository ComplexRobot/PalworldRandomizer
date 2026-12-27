import type { ReactNode } from "react";
import { useStore } from "zustand";
import { TextOf, type Texts } from "../Texts/Texts.ts";
import type { ILicensesCommands } from "./ILicensesCommands.ts";

/** What the section with the licenses shows. */
interface ILicensesSectionProperties {
    /** The texts of the UI. */
    readonly Texts: Texts;

    /** The licenses, which load once for the whole app. */
    readonly Licenses: ILicensesCommands;
}

/**
 * The section with the licenses of everything of others that the app ships, closed until the user opens it. It asks
 * for the licenses each time that the user opens it.
 */
export function LicensesSection(properties: ILicensesSectionProperties): ReactNode {
    const { Licenses: licenses, Texts: texts } = properties;
    const name = TextOf(texts, "LicensesCategoryName");
    const state = useStore(licenses.State);
    return <details className="licenses" onToggle={event => {
        if (event.currentTarget.open) {
            licenses.Load();
        }
    }}>
        <summary>{name}</summary>
        {state.Text === null
            ? <p>{TextOf(texts, state.HasFailed ? "LicensesFailedText" : "LicensesLoadingText")}</p>
            : <textarea className="text-box licenses-text" aria-label={name} readOnly spellCheck={false}
                value={state.Text} />}
    </details>;
}