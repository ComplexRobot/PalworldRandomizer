import { ColorPicker, parseColor } from "@ark-ui/react/color-picker";
import { Menu } from "@ark-ui/react/menu";
import { NumberInput } from "@ark-ui/react/number-input";
import { Portal } from "@ark-ui/react/portal";
import type { ReactNode } from "react";
import { panelTitles, sides, type IPanelMover, type PanelId, type Side } from "../Shared/Panels.ts";

const _firstColor = parseColor("#8fb8de");

/** A number field whose label can be dragged, and a color picker. */
export function Controls(): ReactNode {
    return <div className="controls">
        <NumberInput.Root defaultValue="100" min={0} max={1000} className="field">
            <NumberInput.Scrubber className="scrubber" data-control="scrubber">
                <NumberInput.Label>Level percent</NumberInput.Label>
            </NumberInput.Scrubber>
            <NumberInput.Control className="number">
                <NumberInput.Input data-control="number" />
                <NumberInput.DecrementTrigger>{"\u2212"}</NumberInput.DecrementTrigger>
                <NumberInput.IncrementTrigger>+</NumberInput.IncrementTrigger>
            </NumberInput.Control>
        </NumberInput.Root>
        <ColorPicker.Root defaultValue={_firstColor} className="field">
            <ColorPicker.Label>Accent color</ColorPicker.Label>
            <ColorPicker.Control className="color">
                <ColorPicker.ChannelInput channel="hex" data-control="hex" />
                <ColorPicker.Trigger data-control="color"><ColorPicker.ValueSwatch className="swatch" />
                </ColorPicker.Trigger>
            </ColorPicker.Control>
            <Portal>
                <ColorPicker.Positioner>
                    <ColorPicker.Content className="popup">
                        <ColorPicker.Area className="color-area" data-control="color-area">
                            <ColorPicker.AreaBackground className="color-background" />
                            <ColorPicker.AreaThumb className="thumb" />
                        </ColorPicker.Area>
                        <ColorPicker.ChannelSlider channel="hue" className="hue">
                            <ColorPicker.ChannelSliderTrack className="hue-track" />
                            <ColorPicker.ChannelSliderThumb className="thumb" />
                        </ColorPicker.ChannelSlider>
                    </ColorPicker.Content>
                </ColorPicker.Positioner>
            </Portal>
        </ColorPicker.Root>
    </div>;
}

/** The menu of a panel, which docks and hides it, and the button that hides it. */
export function PanelButtons({ panel, mover }: { readonly panel: PanelId; readonly mover: IPanelMover }): ReactNode {
    const title = panelTitles[panel];
    return <>
        <Menu.Root onSelect={details => {
            if (details.value === "hide") {
                mover.Hide(panel);
            } else {
                mover.Dock(panel, details.value as Side);
            }
        }}>
            <Menu.Trigger className="tool" aria-label={`Move ${title}`} data-control={`menu-${panel}`}>
                {"\u22ef"}
            </Menu.Trigger>
            <Portal>
                <Menu.Positioner>
                    <Menu.Content className="popup">
                        {sides.map(([side, words]) =>
                            <Menu.Item key={side} value={side} className="menu-item">{words}</Menu.Item>)}
                        <Menu.Item value="hide" className="menu-item">Hide at the side</Menu.Item>
                    </Menu.Content>
                </Menu.Positioner>
            </Portal>
        </Menu.Root>
        <button type="button" className="tool" aria-label={`Hide ${title}`} data-control={`hide-${panel}`}
            onClick={() => {
                mover.Hide(panel);
            }}>{"\u2013"}</button>
    </>;
}
