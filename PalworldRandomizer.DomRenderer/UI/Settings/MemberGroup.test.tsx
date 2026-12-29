import Assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { cleanup, render, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import { type ReactNode, useState } from "react";
import EnglishTexts from "../../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import { HasFocus } from "../Shared/TestFocus.ts";
import { DescriptionButtonWords } from "./DescriptionButtonWords.ts";
import { MemberGroup } from "./MemberGroup.tsx";

/** The name of the group of every test. */
const _label = "Overworld Pals";

/** What the group holds. */
const _description = "All spawns outside of dungeons.";

/** The members of the group. */
const _members = "The members";

/** What the group of the tests shows. */
interface IHeldGroupProperties {
    /** The members, or null while nobody knows them. */
    readonly Members?: string | null;

    /** Whether the group is disabled. */
    readonly IsDisabled?: boolean;
}

/** A group that is mixed and closed at first, and takes over each change of the user. */
function HeldGroup(properties: IHeldGroupProperties): ReactNode {
    const { Members: members = _members, IsDisabled: isDisabled = false } = properties;
    const [isOpen, setIsOpen] = useState(false);
    const [isOn, setIsOn] = useState<boolean | null>(null);
    return <MemberGroup Label={_label} Description={_description} Warning={null} IsDisabled={isDisabled}
        ButtonWords={DescriptionButtonWords(EnglishTexts)}
        State={isOn === null ? "Mixed" : isOn ? "On" : "Off"} OnSwitch={setIsOn} IsOpen={isOpen} OnOpen={setIsOpen}>
        {members}
    </MemberGroup>;
}

/** The button that opens and closes the group. */
function NameButton(): HTMLElement {
    return screen.getByRole("button", { name: _label });
}

/** The switch of the group. */
function GroupSwitch(): HTMLInputElement {
    return screen.getByRole("checkbox", { name: _label, description: _description });
}

/** Whether the group shows its members, whether its button tells so, and whether its switch is mixed and on. */
function Shown(): readonly boolean[] {
    return [screen.queryByText(_members) !== null, NameButton().getAttribute("aria-expanded") === "true",
        GroupSwitch().indeterminate, GroupSwitch().checked];
}

afterEach(cleanup);

await test("a click on the name opens and closes the group, and leaves its switch alone", async () => {
    render(<HeldGroup />);
    Assert.deepEqual(Shown(), [false, false, true, false]);
    await userEvent.click(NameButton());
    Assert.deepEqual(Shown(), [true, true, true, false]);
    await userEvent.click(NameButton());
    Assert.deepEqual(Shown(), [false, false, true, false]);
});

await test("a tap on the switch turns the group on, and leaves it closed", async () => {
    render(<HeldGroup />);
    await userEvent.pointer({ keys: "[TouchA]", target: GroupSwitch() });
    Assert.deepEqual(Shown(), [false, false, false, true]);
});

await test("the Tab key reaches the button and then the switch, and each takes its keys", async () => {
    render(<HeldGroup />);
    await userEvent.tab();
    Assert.ok(HasFocus(NameButton()));
    await userEvent.keyboard("{Enter}");
    Assert.deepEqual(Shown(), [true, true, true, false]);
    await userEvent.tab();
    Assert.ok(HasFocus(GroupSwitch()));
    await userEvent.keyboard(" ");
    Assert.deepEqual(Shown(), [true, true, false, true]);
});

await test("a disabled group is gray and keeps its state, but opens", async () => {
    render(<HeldGroup IsDisabled />);
    await userEvent.click(GroupSwitch());
    await userEvent.click(NameButton());
    Assert.deepEqual(Shown(), [true, true, true, false]);
    Assert.equal(document.querySelectorAll(".setting-row[data-disabled=true]").length, 1);
});

await test("without its members, the group has no button, and its name turns the switch", async () => {
    const { rerender } = render(<HeldGroup Members={null} />);
    Assert.equal(screen.queryByRole("button") === null, true);
    await userEvent.click(screen.getByText(_label));
    Assert.equal(GroupSwitch().checked, true);
    GroupSwitch().focus();
    rerender(<HeldGroup />);
    Assert.ok(HasFocus(GroupSwitch()));
    Assert.deepEqual(Shown(), [false, false, false, true]);
});