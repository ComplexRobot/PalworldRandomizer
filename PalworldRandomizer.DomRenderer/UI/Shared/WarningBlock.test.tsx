import Assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { cleanup, render, screen } from "@testing-library/react";
import { WarningBlock } from "./WarningBlock.tsx";

afterEach(cleanup);

await test("the block shows its text as it is, beside the symbol of a warning", () => {
    render(<WarningBlock Text="Many <b>symbols</b> do not work." />);
    const text = screen.getByText("Many <b>symbols</b> do not work.");
    Assert.equal(text.previousElementSibling?.className, "symbol");
    Assert.equal(text.previousElementSibling.textContent, "\uF869");
});