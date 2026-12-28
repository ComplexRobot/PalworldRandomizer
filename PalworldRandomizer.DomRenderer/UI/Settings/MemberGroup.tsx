import { type ComponentProps, type ReactNode, useId } from "react";
import { MixedSwitch } from "../Shared/MixedSwitch.tsx";
import { SymbolText } from "../Shared/SymbolText.tsx";
import type { IRowLook } from "./IRowLook.ts";
import { LabeledRow } from "./LabeledRow.tsx";

/** What a group of members shows and does. */
interface IMemberGroupProperties extends IRowLook, Pick<ComponentProps<typeof MixedSwitch>, "State" | "OnSwitch"> {
    /** The list of the members, which is drawn only while the group is open, or null while nobody knows them. */
    readonly children: ReactNode;

    /** Whether the group is open and shows its members. */
    readonly IsOpen: boolean;

    /** Takes whether the user opened or closed the group. */
    readonly OnOpen: (isOpen: boolean) => void;
}

/**
 * A group with its row, which holds its name, its description and the switch for all its members, and with the list of
 * the members below it. The name is a button that opens and closes the group, also while the group is disabled. Without
 * a list, the name is the label of the switch, as in the other rows.
 */
export function MemberGroup(properties: IMemberGroupProperties): ReactNode {
    const { children: members, State: state, IsOpen: isOpen, OnSwitch: onSwitch, OnOpen: onOpen, ...look } = properties;
    const switchId = useId();
    const nameButton = members === null ? null
        : <button type="button" className="setting-label group-button" aria-expanded={isOpen} onClick={() => {
            onOpen(!isOpen);
        }}>
            <SymbolText Name="ChevronDown" />
            {look.Label}
        </button>;
    return <div>
        <LabeledRow {...look} ControlId={switchId} NameButton={nameButton}>
            {attributes => <MixedSwitch {...attributes} id={switchId} State={state} OnSwitch={onSwitch} />}
        </LabeledRow>
        {isOpen && members}
    </div>;
}