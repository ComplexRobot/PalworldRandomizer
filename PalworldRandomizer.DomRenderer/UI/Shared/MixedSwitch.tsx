import { type ComponentProps, type ReactNode, useLayoutEffect, useRef } from "react";
import { Switch } from "./Switch.tsx";
import type { SwitchState } from "./SwitchState.ts";

/** What a switch for several things shows and does: the properties of a switch, with a state of three. */
interface IMixedSwitchProperties extends Omit<ComponentProps<typeof Switch>, "IsOn" | "ref" | "role"> {
    /** What the switch shows. */
    readonly State: SwitchState;
}

/**
 * A switch for several things, which also shows that they differ. A click then turns all of them on, because the
 * browser takes a mixed checkbox for one that is off. It has the role of a checkbox, since a switch cannot be mixed for
 * assistive technology.
 */
export function MixedSwitch(properties: IMixedSwitchProperties): ReactNode {
    const { State: state, ...attributes } = properties;
    const input = useRef<HTMLInputElement>(null);
    useLayoutEffect(() => {
        if (input.current !== null) {
            input.current.indeterminate = state === "Mixed";
        }
    }, [state]);
    return <Switch {...attributes} role="checkbox" IsOn={state === "On"} ref={input} />;
}