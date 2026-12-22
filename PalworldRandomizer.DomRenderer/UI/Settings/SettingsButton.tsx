import type { ReactNode } from "react";
import { PageTitle } from "../Pages/PageTexts.ts";
import { SymbolText } from "../Shared/SymbolText.tsx";
import type { Texts } from "../Texts/Texts.ts";

/** What the settings button shows and does. */
interface ISettingsButtonProperties {
    /** The texts of the UI. */
    readonly Texts: Texts;

    /** Opens the Settings page. */
    readonly OnClick: () => void;
}

/** The button with the gear, which opens the Settings page and goes by its title. */
export function SettingsButton(properties: ISettingsButtonProperties): ReactNode {
    return <button type="button" className="flat-button" aria-label={PageTitle("Settings", properties.Texts)}
        onClick={properties.OnClick}>
        <SymbolText Name="Settings" />
    </button>;
}