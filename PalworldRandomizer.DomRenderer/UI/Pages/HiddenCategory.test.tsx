import Assert from "node:assert/strict";
import { afterEach, beforeEach, test } from "node:test";
import { cleanup, render } from "@testing-library/react";
import { NextControl } from "../GameFiles/PassingFocus.tsx";
import { HasFocus } from "../Shared/TestFocus.ts";
import { TakeLostFocus } from "./PageFocus.ts";
import { PagePlace } from "./PagePlace.ts";
import { ScrollPlaces } from "./ScrollPlaces.ts";

/** The element with the id. */
function ById(id: string): HTMLElement {
    const element = document.getElementById(id);
    Assert.ok(element);
    return element;
}

/** Draws a page with a button, a text box in a hidden category and one in the category that shows. */
function DrawPage(): void {
    render(<div id="page" role="tabpanel" tabIndex={-1}>
        <button type="button" id="before" />
        <div id="main">
            <div hidden><input id="hidden" type="text" /></div>
            <div><input id="shown" type="text" /></div>
        </div>
    </div>);
}

beforeEach(DrawPage);
afterEach(cleanup);

await test("a page that comes into use gives the focus to no text box of a hidden category", () => {
    new PagePlace(new ScrollPlaces()).TakeFocus(ById("page"));
    Assert.ok(HasFocus(ById("shown")));
});

await test("the control after one that goes with the focus is in no hidden category", () => {
    Assert.ok(NextControl(ById("before")) === ById("shown"));
});

await test("the page takes the focus of a control in a category that is hidden now, and leaves any other", () => {
    ById("hidden").focus();
    TakeLostFocus(ById("main"));
    Assert.ok(HasFocus(ById("page")));
    ById("shown").focus();
    TakeLostFocus(ById("main"));
    Assert.ok(HasFocus(ById("shown")));
});