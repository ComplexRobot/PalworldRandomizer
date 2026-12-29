import { memo, type ReactNode, useId } from "react";
import type { IIconPictures } from "../Icons/IIconPictures.ts";
import type { IVisibleParts } from "../Shared/IVisibleParts.ts";
import { type Texts, TextWith } from "../Texts/Texts.ts";
import { BreakableName } from "./BreakableName.tsx";
import type { IListedMember } from "./IListedMember.ts";
import type { IMemberMarks } from "./IMemberMarks.ts";
import { MemberIcon } from "./MemberIcon.tsx";
import type { MemberKind } from "./MemberKind.ts";
import { MemberLabel, ShownWords } from "./MemberMarks.ts";
import { RowName } from "./SettingTexts.ts";

/** What the tile of a member shows and does. */
interface IMemberTileProperties {
    /** The member. */
    readonly Member: IListedMember;

    /** What the member is. Only a character has an icon. */
    readonly Kind: MemberKind;

    /** Whether the member is on, which does not count while a setting keeps the area as it is in the game. */
    readonly IsOn: boolean;

    /** Whether the whole group is disabled. */
    readonly IsGroupDisabled: boolean;

    /** The internal name of the setting that keeps the area as it is in the game, or null when none does. */
    readonly Keeper: string | null;

    /** What marks an alpha and the kinds of bosses. */
    readonly Marks: IMemberMarks;

    /** The pictures of the icons. */
    readonly Icons: IIconPictures;

    /** Tells whether the tile is near the view. */
    readonly Visible: IVisibleParts;

    /** The texts of the UI. */
    readonly Texts: Texts;

    /** Takes whether the user turned the member of the name on or off. */
    readonly OnSwitch: (name: string, isOn: boolean) => void;
}

/** Draws the tile, a button in the role of a checkbox. */
function DrawMemberTile(properties: IMemberTileProperties): ReactNode {
    const { Member: member, Keeper: keeper, Marks: marks, Texts: texts } = properties;
    const isOn = properties.IsOn && keeper === null;
    const words = ShownWords(member, marks);
    const reasonId = useId();
    return <button type="button" role="checkbox" className="member-tile" aria-checked={isOn}
        aria-label={MemberLabel(member, marks)} aria-describedby={keeper === null ? undefined : reasonId}
        disabled={properties.IsGroupDisabled || keeper !== null} onClick={() => {
            properties.OnSwitch(member.Name, !isOn);
        }}>
        {properties.Kind === "characters" && <MemberIcon Name={member.Icon} Icons={properties.Icons}
            Elements={member.Elements} MarkName={member.IsBoss ? marks.AlphaIcon : null} MarkWord={marks.Alpha.Text}
            Visible={properties.Visible} />}
        <span className="member-title" lang={member.TitleLanguage ?? undefined}>
            <BreakableName Name={member.Title} />
        </span>
        {member.Symbol !== null && <span className="member-symbol"><BreakableName Name={member.Symbol} /></span>}
        {words.length !== 0 && <span className="kind-words">
            {words.map(({ Text: word, Language: language }) => <span className="kind-word" key={word}
                lang={language ?? undefined}>{word}</span>)}
        </span>}
        {keeper !== null && <span className="member-reason" id={reasonId}>
            {TextWith(texts, "KeptAreaText", RowName(keeper, texts))}
        </span>}
    </button>;
}

/** The tile of a member of a group. React draws it anew only when one of its properties changes. */
export const MemberTile: (properties: IMemberTileProperties) => ReactNode = memo(DrawMemberTile);