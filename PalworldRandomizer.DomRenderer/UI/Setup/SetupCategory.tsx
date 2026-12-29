import type { ReactNode } from "react";
import { DatesSection } from "../Dates/DatesSection.tsx";
import { DotNetSection } from "../DotNet/DotNetSection.tsx";
import { GameFilesSection } from "../GameFiles/GameFilesSection.tsx";
import { LanguageSection } from "../Languages/LanguageSection.tsx";
import type { IPageServices } from "../Pages/IPageServices.ts";
import type { SettingsLayout } from "../Settings/SettingsLayout.ts";
import type { Texts } from "../Texts/Texts.ts";

/** What the category Setup shows. */
interface ISetupCategoryProperties {
    /** What the sections of the category act on. */
    readonly Services: IPageServices;

    /** What the tab remembers of the Settings page. */
    readonly Layout: SettingsLayout;

    /** The texts of the UI. */
    readonly Texts: Texts;
}

/** The category Setup of the Settings page: its sections, one below the other. */
export function SetupCategory(properties: ISetupCategoryProperties): ReactNode {
    const { Services: services, Texts: texts } = properties;
    return <div className="setup">
        <LanguageSection Languages={services.Languages} Settings={services.Settings} Texts={texts} />
        {services.GameFiles !== null && <GameFilesSection Files={services.GameFiles} Layout={properties.Layout}
            Texts={texts} />}
        <DatesSection Settings={services.Settings} Texts={texts} />
        {services.DotNet !== null && <DotNetSection Setup={services.DotNet} Texts={texts} />}
    </div>;
}