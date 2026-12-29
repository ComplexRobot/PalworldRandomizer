import Assert from "node:assert/strict";
import { afterEach, mock, test } from "node:test";
import { cleanup, render, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import { type ReactNode, useState } from "react";
import { MixedSwitch } from "./MixedSwitch.tsx";
import type { SwitchState } from "./SwitchState.ts";
import { FirstArguments } from "./TestCalls.ts";

/** The accessible name of the switch. */
const _name = "Pals";

/** What the switch of the tests shows at first and which changes it reports. */
interface IHeldSwitchProperties {
    /** The state at first. */
    readonly First: SwitchState;

    /** Takes each change. */
    readonly OnSwitch: (isOn: boolean) => void;
}

/** A switch that takes over each change of the user. */
function HeldSwitch({ First: first, OnSwitch: onSwitch }: IHeldSwitchProperties): ReactNode {
    const [state, setState] = useState(first);
    return <MixedSwitch aria-label={_name} State={state} OnSwitch={isOn => {
        onSwitch(isOn);
        setState(isOn ? "On" : "Off");
    }} />;
}

/** The switch of the test. */
function ShownSwitch(): HTMLInputElement {
    return screen.getByRole("checkbox", { name: _name });
}

/** The state that the browser tells of the switch. */
function ShownState(): SwitchState {
    const { checked: isChecked, indeterminate: isMixed } = ShownSwitch();
    Assert.equal(isChecked && isMixed, false);
    return isMixed ? "Mixed" : isChecked ? "On" : "Off";
}

afterEach(cleanup);

await test("the switch shows each state, also after a change by the page", () => {
    const { rerender } = render(<MixedSwitch aria-label={_name} State="Mixed" OnSwitch={mock.fn()} />);
    Assert.equal(ShownState(), "Mixed");
    (["On", "Mixed", "Off", "Mixed"] as const).forEach(state => {
        rerender(<MixedSwitch aria-label={_name} State={state} OnSwitch={mock.fn()} />);
        Assert.equal(ShownState(), state);
    });
});

await test("a click turns a mixed switch on, and the next clicks turn it off and on", async () => {
    const onSwitch = mock.fn<(isOn: boolean) => void>();
    render(<HeldSwitch First="Mixed" OnSwitch={onSwitch} />);
    await userEvent.click(ShownSwitch());
    Assert.equal(ShownState(), "On");
    await userEvent.click(ShownSwitch());
    Assert.equal(ShownState(), "Off");
    await userEvent.click(ShownSwitch());
    Assert.deepEqual(FirstArguments(onSwitch), [true, false, true]);
});

await test("the space bar turns a mixed switch on", async () => {
    render(<HeldSwitch First="Mixed" OnSwitch={mock.fn()} />);
    ShownSwitch().focus();
    await userEvent.keyboard(" ");
    Assert.equal(ShownState(), "On");
});

await test("a disabled switch stays mixed at a click", async () => {
    const onSwitch = mock.fn();
    render(<MixedSwitch aria-label={_name} State="Mixed" OnSwitch={onSwitch} disabled />);
    await userEvent.click(ShownSwitch());
    Assert.equal(ShownState(), "Mixed");
    Assert.equal(onSwitch.mock.callCount(), 0);
});