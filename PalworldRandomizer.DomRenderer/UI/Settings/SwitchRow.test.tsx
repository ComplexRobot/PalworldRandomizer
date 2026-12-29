import Assert from "node:assert/strict";
import { afterEach, mock, test } from "node:test";
import { cleanup, render, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import { type ReactNode, useState } from "react";
import EnglishTexts from "../../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import { HasFocus } from "../Shared/TestFocus.ts";
import { DescriptionLinkWords } from "./DescriptionLinkWords.ts";
import type { IRowLook } from "./IRowLook.ts";
import { SwitchRow } from "./SwitchRow.tsx";
import { NumberPart } from "./TestParts.tsx";

/** The name of the setting of every test. */
const _label = "Add To Vanilla";

/** What the setting does. */
const _description = "Adds random groups to those of the game.";

/** The texts of the row of every test. */
const _texts: Omit<IRowLook, "IsDisabled"> = {
    Label: _label, Description: _description, LinkWords: DescriptionLinkWords(EnglishTexts),
};

/** The row of a setting that is off at first, with a chance that counts only while it is on. */
function HeldRow(): ReactNode {
    const [isOn, setIsOn] = useState(false);
    return <SwitchRow {..._texts} IsDisabled={false} IsOn={isOn} OnSwitch={setIsOn}
        Parts={[NumberPart("Chance", 50, !isOn)]} />;
}

/** The switch of the row. */
function SwitchOfRow(): HTMLInputElement {
    return screen.getByRole("switch", { name: _label, description: _description });
}

/** The box with the chance. */
function ChanceBox(): HTMLInputElement {
    return screen.getByRole("spinbutton", { name: `${_label}: Chance`, description: _description });
}

afterEach(cleanup);

await test("a click on the switch or on its name and the space bar each turn the switch", async () => {
    render(<HeldRow />);
    Assert.equal(SwitchOfRow().checked, false);
    await userEvent.click(SwitchOfRow());
    Assert.equal(SwitchOfRow().checked, true);
    await userEvent.click(screen.getByText(_label));
    Assert.equal(SwitchOfRow().checked, false);
    SwitchOfRow().focus();
    await userEvent.keyboard(" ");
    Assert.equal(SwitchOfRow().checked, true);
});

await test("the chance is disabled alone while the switch is off, and keeps its number", async () => {
    render(<HeldRow />);
    const [row] = document.getElementsByClassName("setting-row");
    const [part] = document.getElementsByClassName("row-part");
    await userEvent.type(ChanceBox(), "7");
    Assert.deepEqual([ChanceBox().disabled, ChanceBox().value, SwitchOfRow().disabled], [true, "50", false]);
    Assert.deepEqual([row, part].map(element => element?.getAttribute("data-disabled")), ["false", "true"]);
    await userEvent.click(SwitchOfRow());
    Assert.deepEqual([ChanceBox().disabled, ChanceBox().value], [false, "50"]);
    Assert.equal(part?.getAttribute("data-disabled"), "false");
});

await test("the Tab key goes to the chance and then to the switch, and leaves out a disabled chance", async () => {
    render(<HeldRow />);
    await userEvent.tab();
    Assert.ok(HasFocus(SwitchOfRow()));
    await userEvent.keyboard(" ");
    await userEvent.tab({ shift: true });
    Assert.ok(HasFocus(ChanceBox()));
});

await test("the numbers of a switch stand together without the switch, and a lone switch has none", () => {
    render(<SwitchRow {..._texts} IsDisabled={false} IsOn OnSwitch={mock.fn()}
        Parts={[NumberPart("Rarity 6-7", 18), NumberPart("Rarity 8+", 30)]} />);
    const parts = Array.from(document.getElementsByClassName("row-parts"));
    Assert.deepEqual(parts.map(element => element.getElementsByTagName("input").length), [2]);
    Assert.equal(parts[0]?.contains(SwitchOfRow()), false);
    cleanup();
    render(<SwitchRow {..._texts} IsDisabled={false} IsOn OnSwitch={mock.fn()} />);
    Assert.equal(document.getElementsByClassName("row-parts").length, 0);
    Assert.equal(SwitchOfRow().checked, true);
});

await test("nothing in a disabled row reacts, and the switch still shows whether it is on", async () => {
    const onSwitch = mock.fn();
    render(<SwitchRow {..._texts} IsDisabled IsOn OnSwitch={onSwitch}
        Parts={[NumberPart("Chance", 50)]} />);
    await userEvent.click(SwitchOfRow());
    await userEvent.click(screen.getByText(_label));
    await userEvent.type(ChanceBox(), "7");
    await userEvent.tab();
    Assert.equal(onSwitch.mock.callCount(), 0);
    Assert.deepEqual([SwitchOfRow().checked, SwitchOfRow().disabled], [true, true]);
    Assert.deepEqual([ChanceBox().value, ChanceBox().disabled], ["50", true]);
    Assert.ok(HasFocus(document.body));
    Assert.equal(document.querySelectorAll(".setting-row[data-disabled=true]").length, 1);
});