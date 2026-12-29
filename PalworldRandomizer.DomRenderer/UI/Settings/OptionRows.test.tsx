import Assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { cleanup, render, screen, within } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import { type ReactNode, useState } from "react";
import EnglishTexts from "../../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import { HasFocus } from "../Shared/TestFocus.ts";
import { DescriptionButtonWords } from "./DescriptionButtonWords.ts";
import type { ISettingOption } from "./ISettingOption.ts";
import { OptionRows } from "./OptionRows.tsx";
import { NumberPart } from "./TestParts.tsx";

/** The name of an option of the tests. */
type OptionName = "Everywhere" | "Count" | "Swap";

/** What the group of the tests shows. */
interface IHeldOptionsProperties {
    /** The options that are disabled. */
    readonly Disabled: readonly OptionName[];
}

/** The option of the name, whose texts follow from the name. */
function OptionOf(name: OptionName, isDisabled: boolean): ISettingOption<OptionName> {
    return {
        Name: name, Label: `${name} option`, Description: `What ${name} does.`, IsDisabled: isDisabled,
        ButtonWords: DescriptionButtonWords(EnglishTexts),
    };
}

/** A group of three options, whose second one is chosen at first and has a number that counts while it is. */
function HeldOptions({ Disabled: disabled }: IHeldOptionsProperties): ReactNode {
    const [current, setCurrent] = useState<OptionName>("Count");
    const options = [
        OptionOf("Everywhere", disabled.includes("Everywhere")),
        { ...OptionOf("Count", disabled.includes("Count")), Parts: [NumberPart("Groups", 50, current !== "Count")] },
        OptionOf("Swap", disabled.includes("Swap")),
    ];
    return <OptionRows Label="Method" Options={options} Current={current} OnChoose={setCurrent} />;
}

/** The radio buttons of the group, which goes by its name. */
function Buttons(): readonly HTMLInputElement[] {
    return within(screen.getByRole("radiogroup", { name: "Method" })).getAllByRole("radio");
}

/** The radio button of the option. */
function ButtonOf(name: OptionName): HTMLInputElement {
    return screen.getByRole("radio", { name: `${name} option`, description: `What ${name} does.` });
}

/** The number box of the second option. */
function CountBox(): HTMLInputElement {
    return screen.getByRole("spinbutton", { name: "Count option: Groups", description: "What Count does." });
}

/** Whether each option is chosen. */
function Chosen(): readonly boolean[] {
    return Buttons().map(button => button.checked);
}

afterEach(cleanup);

await test("a click on a radio button or on the name of an option chooses it in place of the other one", async () => {
    render(<HeldOptions Disabled={[]} />);
    Assert.deepEqual(Chosen(), [false, true, false]);
    await userEvent.click(ButtonOf("Swap"));
    Assert.deepEqual(Chosen(), [false, false, true]);
    await userEvent.click(screen.getByText("Everywhere option"));
    Assert.deepEqual(Chosen(), [true, false, false]);
});

await test("a click on the chosen option leaves it chosen", async () => {
    render(<HeldOptions Disabled={[]} />);
    await userEvent.click(ButtonOf("Count"));
    Assert.deepEqual(Chosen(), [false, true, false]);
});

await test("the arrow keys choose the next option and leave out a disabled one", async () => {
    render(<HeldOptions Disabled={["Swap"]} />);
    ButtonOf("Count").focus();
    await userEvent.keyboard("{ArrowDown}");
    Assert.deepEqual(Chosen(), [true, false, false]);
    Assert.ok(HasFocus(ButtonOf("Everywhere")));
});

await test("the number of an option is disabled while another option is chosen", async () => {
    render(<HeldOptions Disabled={[]} />);
    Assert.equal(CountBox().disabled, false);
    await userEvent.click(ButtonOf("Swap"));
    Assert.deepEqual([CountBox().disabled, CountBox().value], [true, "50"]);
});

await test("a group whose options are all disabled still shows which one is chosen, and does not react", async () => {
    render(<HeldOptions Disabled={["Everywhere", "Count", "Swap"]} />);
    await userEvent.click(ButtonOf("Swap"));
    await userEvent.click(screen.getByText("Everywhere option"));
    Assert.deepEqual(Chosen(), [false, true, false]);
    Assert.deepEqual(Buttons().map(button => button.disabled), [true, true, true]);
    Assert.equal(CountBox().disabled, true);
    Assert.equal(document.querySelectorAll(".setting-row[data-disabled=true]").length, 3);
});

await test("two groups on a page each keep their own choice", async () => {
    render(<>
        <HeldOptions Disabled={[]} />
        <OptionRows Label="Weights" Options={[OptionOf("Swap", false)]} Current="Swap" OnChoose={() => {
            Assert.fail("The other group chose an option.");
        }} />
    </>);
    const [everywhere] = Buttons();
    Assert.ok(everywhere);
    await userEvent.click(everywhere);
    Assert.deepEqual(screen.getAllByRole<HTMLInputElement>("radio").map(button => button.checked),
        [true, false, false, true]);
});