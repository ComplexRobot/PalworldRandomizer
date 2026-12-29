import type { ReactNode } from "react";
import { LicensesSection } from "../Licenses/LicensesSection.tsx";
import type { SettingsCategory } from "../Settings/SettingsCategory.ts";
import type { SettingsLayout } from "../Settings/SettingsLayout.ts";
import { SetupCategory } from "../Setup/SetupCategory.tsx";
import type { Texts } from "../Texts/Texts.ts";
import type { IPageServices } from "./IPageServices.ts";

/** What the Settings page shows. */
interface ISettingsPageProperties {
    /** The category that shows. */
    readonly Category: SettingsCategory;

    /** What the categories act on. */
    readonly Services: IPageServices;

    /** What the tab remembers of the page. */
    readonly Layout: SettingsLayout;

    /** The texts of the UI. */
    readonly Texts: Texts;
}

/** The main part of the Settings page, which shows one category at a time. */
export function SettingsPage(properties: ISettingsPageProperties): ReactNode {
    const { Services: services, Layout: layout, Texts: texts } = properties;
    return properties.Category === "Licenses"
        ? <LicensesSection Texts={texts} Licenses={services.Licenses} Layout={layout} />
        : <SetupCategory Services={services} Layout={layout} Texts={texts} />;
}