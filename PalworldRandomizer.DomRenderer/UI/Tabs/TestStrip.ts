import Assert from "node:assert/strict";
import { screen } from "@testing-library/react";

/** The tab at the place in the strip, counted from 0. */
export function TabAt(place: number): HTMLElement {
    const tab = screen.getAllByRole("tab")[place];
    Assert.ok(tab);
    return tab;
}