import Assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { cleanup, render, screen } from "@testing-library/react";
import { WarningBlock } from "./WarningBlock.tsx";

/** The text of the warning, which looks like HTML in one place. */
const _warning = "Many <b>symbols</b> do not work.";

afterEach(cleanup);

await test("the block shows its text as it is, beside the symbol of a warning", () => {
    render(<WarningBlock Text={_warning} />);
    const text = screen.getByText(_warning);
    Assert.equal(text.previousElementSibling?.className, "symbol");
    Assert.equal(text.previousElementSibling.textContent, "\uF869");
});