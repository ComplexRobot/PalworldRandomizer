import { type ReactNode, useLayoutEffect, useRef } from "react";
import { useStore } from "zustand";
import type { SettingsLayout } from "../Settings/SettingsLayout.ts";
import { TextOf, type Texts } from "../Texts/Texts.ts";
import type { ILicensesCommands } from "./ILicensesCommands.ts";

/** What the section with the licenses shows. */
interface ILicensesSectionProperties {
    /** The texts of the UI. */
    readonly Texts: Texts;

    /** The licenses, which load once for the whole app. */
    readonly Licenses: ILicensesCommands;

    /** What the tab remembers of the Settings page. */
    readonly Layout: SettingsLayout;
}

/**
 * The section with the licenses of everything of others that the app ships, closed until the user opens it. Its tab
 * remembers whether it is open and how far its text is scrolled. It asks for the licenses each time that it opens.
 */
export function LicensesSection(properties: ILicensesSectionProperties): ReactNode {
    const { Licenses: licenses, Layout: layout, Texts: texts } = properties;
    const name = TextOf(texts, "LicensesCategoryName");
    const state = useStore(licenses.State);
    const isOpen = useStore(layout, shown => shown.AreLicensesOpen);
    const text = useRef<HTMLTextAreaElement>(null);
    useLayoutEffect(() => {
        if (isOpen && text.current !== null) {
            text.current.scrollTop = layout.getState().LicensesTop;
        }
    }, [layout, isOpen]);
    return <details className="licenses" open={isOpen} onToggle={event => {
        layout.setState({ AreLicensesOpen: event.currentTarget.open });

        if (event.currentTarget.open) {
            licenses.Load();
        }
    }}>
        <summary>{name}</summary>
        {state.Text === null
            ? <p>{TextOf(texts, state.HasFailed ? "LicensesFailedText" : "LicensesLoadingText")}</p>
            : <textarea className="text-box licenses-text" aria-label={name} readOnly spellCheck={false}
                value={state.Text} ref={text} onScroll={event => {
                    layout.setState({ LicensesTop: event.currentTarget.scrollTop });
                }} />}
    </details>;
}