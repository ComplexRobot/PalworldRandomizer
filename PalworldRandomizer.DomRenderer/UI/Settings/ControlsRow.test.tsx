import Assert from "node:assert/strict";
import { afterEach, mock, test } from "node:test";
import { cleanup, render, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import EnglishTexts from "../../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import { Switch } from "../Shared/Switch.tsx";
import { HasFocus } from "../Shared/TestFocus.ts";
import { ControlsRow } from "./ControlsRow.tsx";
import { DescriptionButtonWords } from "./DescriptionButtonWords.ts";
import type { IRowPart } from "./IRowPart.ts";
import { NumberPart } from "./TestParts.tsx";

/** What the setting of every test does. */
const _description = "Sets how many characters a group has.";

/** Draws the row of the parts, and returns its number boxes. */
function DrawRow(parts: readonly IRowPart[], isDisabled: boolean): readonly HTMLInputElement[] {
    render(<ControlsRow Label="Group Size" Description={_description} IsDisabled={isDisabled} Parts={parts}
        ButtonWords={DescriptionButtonWords(EnglishTexts)} />);
    return screen.getAllByRole("spinbutton", { description: _description });
}

afterEach(cleanup);

await test("each control goes by the name of its row and its caption, and the caption gives it the focus", async () => {
    const boxes = DrawRow([NumberPart("Minimum", 1), NumberPart("Maximum", 3)], false);
    Assert.deepEqual(boxes.map(box => box.getAttribute("aria-label")), ["Group Size: Minimum", "Group Size: Maximum"]);
    await userEvent.click(screen.getByText("Maximum"));
    Assert.deepEqual(boxes.map(HasFocus), [false, true]);
    Assert.equal(document.querySelectorAll("label").length, boxes.length);
});

await test("a disabled part leaves the others of its row enabled", () => {
    const boxes = DrawRow([NumberPart("Minimum", 1), NumberPart("Maximum", 3, true)], false);
    Assert.deepEqual(boxes.map(box => box.disabled), [false, true]);
});

await test("a disabled row disables every part, which keep their values", () => {
    const boxes = DrawRow([NumberPart("Hours", 1), NumberPart("Minutes", 2), NumberPart("Seconds", 3)], true);
    Assert.deepEqual(boxes.map(box => box.disabled), [true, true, true]);
    Assert.deepEqual(boxes.map(box => box.value), ["1", "2", "3"]);
    Assert.equal(document.querySelectorAll("[data-disabled=true]").length, boxes.length + 1);
});

await test("a part can be a switch", async () => {
    const onSwitch = mock.fn((isOn: boolean) => isOn);
    DrawRow([NumberPart("Number", 7), {
        Caption: "Locked",
        IsDisabled: false,
        Draw: attributes => <Switch {...attributes} IsOn={false} OnSwitch={onSwitch} />,
    }], false);
    await userEvent.click(screen.getByRole("switch", { name: "Group Size: Locked" }));
    Assert.deepEqual(onSwitch.mock.calls.map(call => call.arguments), [[true]]);
});