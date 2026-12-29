import { type ComponentProps, type ReactNode, useId } from "react";
import { MixedSwitch } from "../Shared/MixedSwitch.tsx";
import { SymbolText } from "../Shared/SymbolText.tsx";
import { WarningBlock } from "../Shared/WarningBlock.tsx";
import type { IRowLook } from "./IRowLook.ts";
import { LabeledRow } from "./LabeledRow.tsx";

/** What a group of members shows and does. */
interface IMemberGroupProperties extends IRowLook, Pick<ComponentProps<typeof MixedSwitch>, "State" | "OnSwitch"> {
    /** The list of the members, which is drawn only while the group is open, or null while nobody knows them. */
    readonly children: ReactNode;

    /** What the user has to know before turning the group or a member on, or null for nothing. */
    readonly Warning?: string | null;

    /** Whether the group is open and shows its members. */
    readonly IsOpen: boolean;

    /** Takes whether the user opened or closed the group. */
    readonly OnOpen: (isOpen: boolean) => void;
}

/**
 * A group with its row, which holds its name, its description and the switch for all its members, and with the list of
 * the members below it. A warning stands between the two, and a screen reader tells it with the description. The name
 * is a button that opens and closes the group, also while the group is disabled. Without a list, the name is the label
 * of the switch, as in the other rows.
 */
export function MemberGroup(properties: IMemberGroupProperties): ReactNode {
    const { children: members, Label: label, IsOpen: isOpen, OnOpen: onOpen } = properties;
    const { IsDisabled: isDisabled = false, Warning: warning = null } = properties;
    const switchId = useId();
    const warningId = useId();
    const nameButton = members === null ? null
        : <button type="button" className="setting-label group-button" aria-expanded={isOpen} onClick={() => {
            onOpen(!isOpen);
        }}>
            <SymbolText Name="ChevronDown" />
            {label}
        </button>;
    return <div className="member-group">
        <LabeledRow Label={label} Description={properties.Description} ButtonWords={properties.ButtonWords}
            IsDisabled={isDisabled} ControlId={switchId} NameButton={nameButton}>
            {attributes => <MixedSwitch {...attributes} id={switchId} State={properties.State}
                OnSwitch={properties.OnSwitch} aria-describedby={warning === null ? attributes["aria-describedby"]
                    : `${attributes["aria-describedby"]} ${warningId}`} />}
        </LabeledRow>
        {warning !== null && <div className="group-warning" id={warningId}>
            <WarningBlock Text={warning} />
        </div>}
        {isOpen && members}
    </div>;
}