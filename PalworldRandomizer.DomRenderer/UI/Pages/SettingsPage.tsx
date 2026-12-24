import type { ReactNode } from "react";
import type { ErrorLog } from "../Host/ErrorLog.js";
import { LicensesSection } from "../Licenses/LicensesSection.tsx";
import type { Texts } from "../Texts/Texts.ts";

/** What the Settings page shows. */
interface ISettingsPageProperties {
    /** The texts of the UI. */
    readonly Texts: Texts;

    /** The log of the errors that the page meets. */
    readonly ErrorLog: ErrorLog;
}

/** The Settings page, which shows the licenses of everything of others that the app ships. */
export function SettingsPage(properties: ISettingsPageProperties): ReactNode {
    return <LicensesSection Texts={properties.Texts} ErrorLog={properties.ErrorLog} />;
}