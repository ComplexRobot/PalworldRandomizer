import Assert from "node:assert/strict";
import { screen } from "@testing-library/react";

/** The tab at the place in the strip, counted from 0. */
export function TabAt(place: number): HTMLElement {
    const tab = screen.getAllByRole("tab")[place];
    Assert.ok(tab);
    return tab;
}

/** The titles of the open tabs, with a star after that of the selected one. */
export function TabTitles(): readonly string[] {
    return screen.getAllByRole("tab")
        .map(tab => `${tab.querySelector(".tab-title")?.textContent ?? ""}${tab.ariaSelected === "true" ? "*" : ""}`);
}

/** The plus, which opens a new tab. */
export function Plus(): HTMLElement {
    return screen.getByRole("button", { name: "New tab" });
}