import Assert from "node:assert/strict";
import { afterEach, mock, test } from "node:test";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import type { ReactNode } from "react";
import { LongList } from "./LongList.tsx";
import { Switch } from "./Switch.tsx";
import { HasFocus } from "./TestFocus.ts";
import { AddLayout } from "./TestLayout.ts";

/** The names of the rows. */
const _names: readonly string[] = ["Lamball", "Cattiva", "Chikipi", "Lifmunk"];

/** What the list of the tests shows. */
interface IRowsProperties {
    /** The names of the rows that are disabled. */
    readonly Disabled?: readonly string[];
}

/** A list with a switch in each row. */
function Rows({ Disabled: disabled = [] }: IRowsProperties): ReactNode {
    return <LongList>
        {_names.map(name => <li key={name}>
            <Switch aria-label={name} IsOn={false} OnSwitch={mock.fn()} disabled={disabled.includes(name)} />
        </li>)}
    </LongList>;
}

/** The switch of the row. */
function SwitchOf(name: string): HTMLElement {
    return screen.getByRole("switch", { name });
}

/** Whether the element that has the focus takes the key press for itself, so that the browser does not scroll. */
function Takes(key: string, modifiers: KeyboardEventInit = {}): boolean {
    const press: KeyboardEventInit = { ...modifiers, key };
    return !fireEvent.keyDown(document.activeElement ?? document.body, press);
}

AddLayout();
afterEach(cleanup);

await test("the Down key goes through all rows and the Up key goes back", () => {
    render(<Rows />);
    SwitchOf("Lamball").focus();
    _names.slice(1).forEach(name => {
        Assert.ok(Takes("ArrowDown"));
        Assert.ok(HasFocus(SwitchOf(name)), name);
    });
    _names.slice(0, -1).reverse().forEach(name => {
        Assert.ok(Takes("ArrowUp"));
        Assert.ok(HasFocus(SwitchOf(name)), name);
    });
});

await test("a key past an end, with a modifier key or without a direction stays with the browser", () => {
    render(<Rows />);
    SwitchOf("Lamball").focus();
    Assert.equal(Takes("ArrowUp"), false);
    Assert.equal(Takes("ArrowDown", { ctrlKey: true }), false);
    Assert.equal(Takes("PageDown"), false);
    Assert.ok(HasFocus(SwitchOf("Lamball")));
    SwitchOf("Lifmunk").focus();
    Assert.equal(Takes("ArrowDown"), false);
    Assert.ok(HasFocus(SwitchOf("Lifmunk")));
});

await test("the keys pass over a disabled row", () => {
    render(<Rows Disabled={["Cattiva", "Lifmunk"]} />);
    SwitchOf("Lamball").focus();
    Assert.ok(Takes("ArrowDown"));
    Assert.ok(HasFocus(SwitchOf("Chikipi")));
    Assert.equal(Takes("ArrowDown"), false);
});