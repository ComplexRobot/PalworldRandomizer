import Assert from "node:assert/strict";
import { test } from "node:test";
import { BrowserErrorLog } from "../Browser/BrowserErrorLog.ts";
import { NewWindow } from "./NewWindow.ts";

/** The address of a page that has a storage. */
const _address = "https://example.com/";

/** The key of the storage under which the log lies. */
const _key = "Palworld-Randomizer/error-log.txt";

/** The most characters that the log holds. */
const _maximumLength = 100_000;

await test("an entry is the time in UTC, the whole text and two empty lines, and follows the one before", () => {
    const page = NewWindow(_address);
    const log = new BrowserErrorLog(page);
    log.Add("TypeError: no tab\n    at Tab.tsx:1");
    log.Add("second");
    const time = "\\d{4}-\\d\\d-\\d\\d \\d\\d:\\d\\d:\\d\\dZ";
    Assert.match(page.localStorage.getItem(_key) ?? "",
        new RegExp(`^${time}\nTypeError: no tab\n    at Tab\\.tsx:1\n\n\n${time}\nsecond\n\n\n$`));
});

await test("a full log drops its oldest text", () => {
    const page = NewWindow(_address);
    page.localStorage.setItem(_key, `oldest${"x".repeat(_maximumLength)}`);
    new BrowserErrorLog(page).Add("newest");
    const text = page.localStorage.getItem(_key) ?? "";
    Assert.equal(text.length, _maximumLength);
    Assert.match(text, /^x+\d{4}-.+\nnewest\n\n\n$/);
});

await test("an entry goes to the console when the browser refuses the storage", context => {
    const write = context.mock.method(console, "error", () => undefined);
    new BrowserErrorLog(NewWindow()).Add("planted");
    Assert.equal(write.mock.callCount(), 1);
    Assert.match(String(write.mock.calls[0]?.arguments[0]), /^SecurityError: .+\n\d{4}-.+\nplanted\n\n\n$/);
});

await test("the log takes each error and rejection that no code handles until its watch ends", () => {
    const page = NewWindow(_address);
    const log = new BrowserErrorLog(page);
    const rejection: Partial<PromiseRejectionEvent> = { reason: "no runtime" };

    /** Has the page meet the error and the rejection. */
    function MeetErrors(): void {
        page.dispatchEvent(new page.ErrorEvent("error", { error: "no script", message: "" }));
        page.dispatchEvent(Object.assign(new page.Event("unhandledrejection"), rejection));
    }

    MeetErrors();
    Assert.equal(page.localStorage.getItem(_key), null);
    log.Watch();
    MeetErrors();
    const watched = page.localStorage.getItem(_key);
    Assert.match(watched ?? "", /^.+Z\nno script\n\n\n.+Z\nno runtime\n\n\n$/);
    log.EndWatch();
    MeetErrors();
    Assert.equal(page.localStorage.getItem(_key), watched);
});