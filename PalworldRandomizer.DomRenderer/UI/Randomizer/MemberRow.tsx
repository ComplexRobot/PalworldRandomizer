import { memo, type ReactNode, useId } from "react";
import type { IIconPictures } from "../Icons/IIconPictures.ts";
import { Switch } from "../Shared/Switch.tsx";
import type { VisibleParts } from "../Shared/VisibleParts.ts";
import type { Texts } from "../Texts/Texts.ts";
import type { IListedMember } from "./IListedMember.ts";
import { MemberIcon } from "./MemberIcon.tsx";
import type { MemberKind } from "./MemberKind.ts";
import { MarkerOf, MemberLabel } from "./MemberTexts.ts";

/** What the row of a member shows and does. */
interface IMemberRowProperties {
    /** The member. */
    readonly Member: IListedMember;

    /** What the member is. Only a character has an icon. */
    readonly Kind: MemberKind;

    /** Whether the member is on. */
    readonly IsOn: boolean;

    /** Whether the switch is disabled. */
    readonly IsDisabled: boolean;

    /** The pictures of the icons. */
    readonly Icons: IIconPictures;

    /** Tells whether the icon is in view. */
    readonly Visible: VisibleParts;

    /** The texts of the UI. */
    readonly Texts: Texts;

    /** Takes whether the user turned the member of the name on or off. */
    readonly OnSwitch: (name: string, isOn: boolean) => void;
}

/** Draws the row, which is the label of its switch, so that a click anywhere in it turns the switch. */
function DrawMemberRow(properties: IMemberRowProperties): ReactNode {
    const { Member: member, Texts: texts } = properties;
    const marker = MarkerOf(member, texts);
    const switchId = useId();
    return <label className="member-row" htmlFor={switchId}>
        {properties.Kind === "characters" && <MemberIcon Name={member.Icon} Icons={properties.Icons}
            Visible={properties.Visible} />}
        <span className="member-texts">
            <span className="member-title" lang={member.TitleLanguage ?? undefined}>{member.Title}</span>
            {marker !== null && <span className="boss-marker">{marker}</span>}
            {member.Symbol !== null && <span className="member-symbol">{member.Symbol}</span>}
        </span>
        <Switch id={switchId} aria-label={MemberLabel(member, texts)} disabled={properties.IsDisabled}
            IsOn={properties.IsOn} OnSwitch={isOn => {
                properties.OnSwitch(member.Name, isOn);
            }} />
    </label>;
}

/** The row of a member of a group. React draws it anew only when one of its properties changes. */
export const MemberRow: (properties: IMemberRowProperties) => ReactNode = memo(DrawMemberRow);