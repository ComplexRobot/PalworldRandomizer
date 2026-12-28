import type { ComponentProps, ReactNode } from "react";

/**
 * What a switch shows and does: the attributes of an input of HTML, whether it is on, and its action. Its role is that
 * of a switch unless another one is given.
 */
interface ISwitchProperties extends Omit<ComponentProps<"input">, "type" | "checked" | "onChange"> {
    /** Whether the switch is on. */
    readonly IsOn: boolean;

    /** Takes whether the user turned the switch on or off. */
    readonly OnSwitch: (isOn: boolean) => void;
}

/** A switch for what is on or off, which a click or the space bar turns. */
export function Switch(properties: ISwitchProperties): ReactNode {
    const { IsOn: isOn, OnSwitch: onSwitch, ...attributes } = properties;
    return <input type="checkbox" role="switch" className="switch" {...attributes} checked={isOn} onChange={event => {
        onSwitch(event.target.checked);
    }} />;
}