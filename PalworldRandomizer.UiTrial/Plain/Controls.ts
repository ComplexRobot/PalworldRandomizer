import * as colorPicker from "@zag-js/color-picker";
import * as menu from "@zag-js/menu";
import * as numberInput from "@zag-js/number-input";
import { normalizeProps } from "@zag-js/vanilla";
import { panelTitles, sides, type IPanelMover, type PanelId, type Side } from "../Shared/Panels.ts";
import { Control, NextId } from "./General/Control.ts";
import { Make } from "./General/Make.ts";
import type { Scope } from "./General/Scope.ts";

/** A number field whose label can be dragged, and a color picker. */
export function Controls(scope: Scope): HTMLElement {
    return Make("div", "controls", {}, NumberField(scope), ColorField(scope));
}

/** The number field. */
function NumberField(scope: Scope): HTMLElement {
    const control = new Control(scope, numberInput.machine, { id: NextId(), defaultValue: "100", min: 0, max: 1000 },
        service => numberInput.connect(service, normalizeProps));
    const label = control.Part(Make("label", "", {}, "Level percent"), api => api.getLabelProps());
    const element = control.Part(Make("div", "field", {},
        control.Part(Make("div", "scrubber", { "data-control": "scrubber" }, label), api => api.getScrubberProps()),
        control.Part(Make("div", "number", {},
            control.Part(Make("input", "", { "data-control": "number" }), api => api.getInputProps()),
            control.Part(Make("button", "", {}, "\u2212"), api => api.getDecrementTriggerProps()),
            control.Part(Make("button", "", {}, "+"), api => api.getIncrementTriggerProps())),
        api => api.getControlProps())), api => api.getRootProps());
    requestAnimationFrame(() => {
        control.Start();
    });
    return element;
}

/** The color picker. */
function ColorField(scope: Scope): HTMLElement {
    const control = new Control(scope, colorPicker.machine, { id: NextId(),
        defaultValue: colorPicker.parse("#8fb8de") }, service => colorPicker.connect(service, normalizeProps));
    const hue = { channel: "hue" } as const;
    const popup = control.Part(Make("div", "", {},
        control.Part(Make("div", "popup", {},
            control.Part(Make("div", "color-area", { "data-control": "color-area" },
                control.Part(Make("div", "color-background"), api => api.getAreaBackgroundProps()),
                control.Part(Make("div", "thumb"), api => api.getAreaThumbProps())), api => api.getAreaProps()),
            control.Part(Make("div", "hue", {},
                control.Part(Make("div", "hue-track"), api => api.getChannelSliderTrackProps(hue)),
                control.Part(Make("div", "thumb"), api => api.getChannelSliderThumbProps(hue))),
            api => api.getChannelSliderProps(hue))), api => api.getContentProps())), api => api.getPositionerProps());
    const swatch = Make("div", "swatch");
    const element = control.Part(Make("div", "field", {},
        control.Part(Make("label", "", {}, "Accent color"), api => api.getLabelProps()),
        control.Part(Make("div", "color", {},
            control.Part(Make("input", "", { "data-control": "hex" }), api => api.getChannelInputProps({
                channel: "hex" })),
            control.Part(Make("button", "", { "data-control": "color" }, control.Part(swatch,
                api => api.getSwatchProps({ value: api.value }))), api => api.getTriggerProps())),
        api => api.getControlProps())), api => api.getRootProps());
    ShowPopup(scope, control, popup);
    return element;
}

/** Keeps the popup in the body of the page while the scope is open, and starts the control. */
function ShowPopup<Api>(scope: Scope, control: Control<Api>, popup: HTMLElement): void {
    document.body.append(popup);
    scope.Add(() => {
        popup.remove();
    });
    requestAnimationFrame(() => {
        control.Start();
    });
}

/** The menu of a panel, which docks and hides it, and the button that hides it. */
export function PanelButtons(scope: Scope, panel: PanelId, mover: IPanelMover): HTMLElement[] {
    const title = panelTitles[panel];
    const control = new Control(scope, menu.machine, {
        id: NextId(),
        onSelect: (details: { value: string }) => {
            if (details.value === "hide") {
                mover.Hide(panel);
            } else {
                mover.Dock(panel, details.value as Side);
            }
        },
    }, service => menu.connect(service, normalizeProps));
    const items = [...sides, ["hide", "Hide at the side"] as const].map(([value, words]) =>
        control.Part(Make("div", "menu-item", {}, words), api => api.getItemProps({ value })));
    const popup = control.Part(Make("div", "", {},
        control.Part(Make("div", "popup", {}, ...items), api => api.getContentProps())),
    api => api.getPositionerProps());
    const trigger = control.Part(Make("button", "tool", { "aria-label": `Move ${title}`,
        "data-control": `menu-${panel}` }, "\u22ef"), api => api.getTriggerProps());
    const hide = Make("button", "tool", { "type": "button", "aria-label": `Hide ${title}`,
        "data-control": `hide-${panel}` }, "\u2013");
    hide.addEventListener("click", () => {
        mover.Hide(panel);
    });
    ShowPopup(scope, control, popup);
    return [trigger, hide];
}
