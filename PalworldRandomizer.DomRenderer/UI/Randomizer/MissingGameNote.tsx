import type { ReactNode } from "react";
import { TextOf, type Texts } from "../Texts/Texts.ts";
import type { MemberKind } from "./MemberKind.ts";
import { MemberTextNames } from "./MemberTexts.ts";

/** What the note shows and does. */
interface IMissingGameNoteProperties {
    /** What the user could choose with the game files. */
    readonly Kind: MemberKind;

    /** The texts of the UI. */
    readonly Texts: Texts;

    /** Opens the place where the app takes the game files, or null when the host offers none. */
    readonly OnOpenSetup: (() => void) | null;
}

/** The note that the single choices need the game files, with a button that leads to the boxes of these files. */
export function MissingGameNote(properties: IMissingGameNoteProperties): ReactNode {
    const { Texts: texts, OnOpenSetup: onOpenSetup } = properties;
    return <div className="missing-game-note">
        <p>{TextOf(texts, MemberTextNames(properties.Kind).MissingGame)}</p>
        {onOpenSetup !== null && <button type="button" className="flat-button framed-button" onClick={onOpenSetup}>
            {TextOf(texts, "OpenSetupName")}
        </button>}
    </div>;
}