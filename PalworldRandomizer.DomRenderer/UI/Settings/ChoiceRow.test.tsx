import Assert from "node:assert/strict";
import { afterEach, mock, test } from "node:test";
import { cleanup, render, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import { ChoiceRow } from "./ChoiceRow.tsx";

/** Draws the row with its second choice, and returns its dropdown and a function that gives the choices of the user. */
function DrawRow(isDisabled: boolean) {
    const onChoose = mock.fn((choice: string) => choice);
    render(<ChoiceRow Label="Mode" Description="What the mode does." IsDisabled={isDisabled}
        Choices={["Full", "Random"]} Current="Random" NameOf={choice => `${choice} mode`} OnChoose={onChoose} />);
    const dropdown: HTMLSelectElement = screen.getByRole("combobox",
        { name: "Mode", description: "What the mode does." });
    return { Dropdown: dropdown, Choices: () => onChoose.mock.calls.map(call => call.arguments[0]) };
}

afterEach(cleanup);

await test("a dropdown reports the choice of the user", async () => {
    const row = DrawRow(false);
    await userEvent.selectOptions(row.Dropdown, "Full mode");
    Assert.deepEqual(row.Choices(), ["Full"]);
    Assert.equal(row.Dropdown.closest(".setting-row")?.getAttribute("data-disabled"), "false");
});

await test("a disabled dropdown still shows its choice, and the user cannot change it", async () => {
    const row = DrawRow(true);
    await userEvent.selectOptions(row.Dropdown, "Full mode");
    Assert.deepEqual(row.Choices(), []);
    Assert.ok(row.Dropdown.disabled);
    Assert.equal(row.Dropdown.selectedOptions[0]?.textContent, "Random mode");
    Assert.equal(row.Dropdown.closest(".setting-row")?.getAttribute("data-disabled"), "true");
});