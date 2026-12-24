import { type ReactNode, useState } from "react";
import type { ErrorLog } from "../Host/ErrorLog.js";
import { TextOf, type Texts } from "../Texts/Texts.ts";
import type { INoticesState } from "./INoticesState.ts";
import { LoadNotices } from "./LoadNotices.ts";

/** What the section with the licenses shows. */
interface ILicensesSectionProperties {
    /** The texts of the UI. */
    readonly Texts: Texts;

    /** The log that gets the reason of a failed load. */
    readonly ErrorLog: ErrorLog;
}

/** The state of a section that has no licenses yet. */
const _notLoaded: INoticesState = { Text: null, HasFailed: false };

/**
 * The section with the licenses of everything of others that the app ships, closed until the user opens it. It loads
 * them when the user opens it, also after a load that failed, but not while a load runs.
 */
export function LicensesSection(properties: ILicensesSectionProperties): ReactNode {
    const texts = properties.Texts;
    const name = TextOf(texts, "LicensesSectionName");
    const [state, setState] = useState(_notLoaded);
    const [isLoading, setIsLoading] = useState(false);

    /** Loads the licenses and shows meanwhile that it does. */
    async function Load(): Promise<void> {
        setIsLoading(true);
        setState(_notLoaded);
        setState(await LoadNotices(properties.ErrorLog));
        setIsLoading(false);
    }

    return <details className="licenses" onToggle={event => {
        if (event.currentTarget.open && state.Text === null && !isLoading) {
            void Load();
        }
    }}>
        <summary>{name}</summary>
        {state.Text === null
            ? <p>{TextOf(texts, state.HasFailed ? "LicensesFailedText" : "LicensesLoadingText")}</p>
            : <textarea className="licenses-text" aria-label={name} readOnly spellCheck={false} value={state.Text} />}
    </details>;
}