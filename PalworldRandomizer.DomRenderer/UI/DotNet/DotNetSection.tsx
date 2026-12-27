import { type ReactNode, useId, useLayoutEffect, useRef, useState } from "react";
import type { DotNetState } from "../Host/DotNetState.js";
import type { IDotNetSetup } from "../Host/IDotNetSetup.js";
import { TextOf, type Texts } from "../Texts/Texts.ts";
import type { IToastContent } from "../Toasts/IToastContent.ts";
import { ToastExtras } from "../Toasts/ToastExtras.tsx";
import { DotNetContent } from "./DotNetContent.ts";
import { SectionFocus } from "./SectionFocus.ts";

/** What the section about .NET shows and acts on. */
interface IDotNetSectionProperties {
    /** The installation of .NET. */
    readonly Setup: IDotNetSetup;

    /** The texts of the UI. */
    readonly Texts: Texts;
}

/** What the section shows about one kind of state. */
interface IStateSectionProperties {
    /** What the toast about the state says. */
    readonly Content: IToastContent;

    /** The way of the focus from one of these sections to the next. */
    readonly Focus: SectionFocus;

    /** The texts of the UI. */
    readonly Texts: Texts;
}

/**
 * The section for one kind of state. It goes by the name of .NET alone, because a screen reader that gets there with
 * the focus has read out the state from the toast already.
 */
function StateSection(properties: IStateSectionProperties): ReactNode {
    const { Content: content, Focus: focus, Texts: texts } = properties;
    const headingId = useId();
    const section = useRef<HTMLElement>(null);
    useLayoutEffect(() => section.current === null ? undefined : focus.Enter(section.current), [focus]);
    return <section className="setup-section" aria-labelledby={headingId} tabIndex={-1} ref={section}>
        <h2 id={headingId}>{TextOf(texts, "DotNetSectionName")}</h2>
        <p className="dotnet-title">{content.Title(texts)}</p>
        <p className="dotnet-text">{content.Text(texts)}</p>
        <ToastExtras Content={content} Texts={texts} />
    </section>;
}

/**
 * The section of Setup about an installation of .NET, which says and offers what the toast about it does, also after
 * the user closed the toast. Nothing shows before an installation starts and once .NET is installed.
 */
export function DotNetSection(properties: IDotNetSectionProperties): ReactNode {
    const { Setup: setup, Texts: texts } = properties;
    const [state, setState] = useState<DotNetState | null>(null);
    const [focus] = useState(() => new SectionFocus());
    const kind = state?.Kind;
    useLayoutEffect(() => setup.Watch(setState), [setup]);
    useLayoutEffect(() => {
        focus.Leave();
    }, [focus, kind]);
    const content = state === null || state.Kind === "Installed" ? null : DotNetContent(state, setup);
    return content === null ? null : <StateSection key={kind} Content={content} Focus={focus} Texts={texts} />;
}