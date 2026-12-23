import type { ReactNode } from "react";
import { LicensesSection } from "../Licenses/LicensesSection.tsx";
import type { Texts } from "../Texts/Texts.ts";
import { PageTitle } from "./PageTexts.ts";
import { TitlePage } from "./TitlePage.tsx";

/** What the Settings page shows. */
interface ISettingsPageProperties {
    /** The texts of the UI. */
    readonly Texts: Texts;
}

/** The Settings page: its title and at its end the licenses. */
export function SettingsPage(properties: ISettingsPageProperties): ReactNode {
    const texts = properties.Texts;
    return <>
        <TitlePage Title={PageTitle("Settings", texts)} />
        <LicensesSection Texts={texts} />
    </>;
}