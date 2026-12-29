import Assert from "node:assert/strict";
import { afterEach, mock, test } from "node:test";
import { cleanup, render, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import EnglishTexts from "../../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import { FirstArguments } from "../Shared/TestCalls.ts";
import { ChoiceRow } from "./ChoiceRow.tsx";
import { DescriptionButtonWords } from "./DescriptionButtonWords.ts";

/** The name of the setting of every test. */
const _label = "Mode";

/** What the setting does. */
const _description = "What the mode does.";

/** Draws the row with its second choice, and returns its dropdown and a function that gives the choices of the user. */
function DrawRow(isDisabled: boolean) {
    const onChoose = mock.fn((choice: string) => choice);
    render(<ChoiceRow Label={_label} Description={_description} IsDisabled={isDisabled}
        ButtonWords={DescriptionButtonWords(EnglishTexts)} Choices={["Full", "Random"]} Current="Random"
        NameOf={choice => `${choice} mode`} OnChoose={onChoose} />);
    const dropdown: HTMLSelectElement = screen.getByRole("combobox", { name: _label, description: _description });
    return { Dropdown: dropdown, Choices: () => FirstArguments(onChoose) };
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