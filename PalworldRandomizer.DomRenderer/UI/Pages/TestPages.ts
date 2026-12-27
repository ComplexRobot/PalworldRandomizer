import Assert from "node:assert/strict";
import { TabElementId } from "../Tabs/TabElementId.ts";
import { PageSelector } from "./PageAround.ts";

/** The page of the tab of the number, also while it is hidden. */
export function PageOf(id: number): HTMLElement {
    const page = document.querySelector<HTMLElement>(`${PageSelector}[aria-labelledby=${TabElementId(id)}]`);
    Assert.ok(page);
    return page;
}

/** The left, the top, the width and the height of the place of the page of the tab, in percent of the page area. */
export function PercentsOf(id: number): readonly number[] {
    const style = PageOf(id).parentElement?.style;
    Assert.ok(style);
    return [style.left, style.top, style.width, style.height]
        .map(length => Math.round(Number(/[\d.]+(?=%)/.exec(length)?.[0])));
}