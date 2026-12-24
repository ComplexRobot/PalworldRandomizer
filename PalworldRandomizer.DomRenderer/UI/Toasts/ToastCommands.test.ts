import Assert from "node:assert/strict";
import { test } from "node:test";
import type { IToastContent } from "./IToastContent.ts";
import { MinorToastMilliseconds, MostToasts, ToastCommands } from "./ToastCommands.ts";

/** The important toast of the title. */
function Important(title: string): IToastContent {
    return { Title: () => title, Text: () => "Text", Important: true };
}

/** The toast of the title that is not important. */
function Minor(title: string): IToastContent {
    return { ...Important(title), Important: false };
}

/** The number of timers that are running. */
function TimerCount(): number {
    return process.getActiveResourcesInfo().filter(name => name === "Timeout").length;
}

/** The titles of the toasts on the screen, in their order. */
function Titles(toasts: ToastCommands): readonly string[] {
    return toasts.State.getState().Toasts.map(toast => toast.Title({}));
}

await test("ten toasts stay in the order they came, and one more closes the oldest", () => {
    const toasts = new ToastCommands();
    const titles = Array.from(Array(MostToasts + 1).keys(), place => `Toast ${String(place)}`);
    titles.slice(0, MostToasts).forEach(title => {
        toasts.Show(Important(title));
    });
    Assert.equal(Titles(toasts).length, 10);
    Assert.deepEqual(Titles(toasts), titles.slice(0, MostToasts));
    toasts.Show(Important(titles.at(-1) ?? ""));
    Assert.deepEqual(Titles(toasts), titles.slice(1));
});

await test("newer toasts push out no toast that stays open, and still are no more than ten", () => {
    const toasts = new ToastCommands();
    const titles = Array.from(Array(2 * MostToasts).keys(), place => `Toast ${String(place)}`);
    toasts.Show({ ...Important("Needed"), StaysOpen: true });
    titles.forEach(title => {
        toasts.Show(Important(title));
    });
    Assert.deepEqual(Titles(toasts), ["Needed", ...titles.slice(1 - MostToasts)]);
    toasts.Close(1);
    Assert.deepEqual(Titles(toasts), titles.slice(1 - MostToasts));
});

await test("a toast closes alone, also when another one says the same", () => {
    const toasts = new ToastCommands();
    ["Same", "Same", "Other"].forEach(title => {
        toasts.Show(Important(title));
    });
    const [first, second, third] = toasts.State.getState().Toasts;
    Assert.ok(second);
    toasts.Close(second.Id);
    Assert.deepEqual(toasts.State.getState().Toasts, [first, third]);
    toasts.Close(second.Id);
    Assert.deepEqual(toasts.State.getState().Toasts, [first, third]);
});

await test("a toast that is not important closes after five seconds, and an important one stays", context => {
    context.mock.timers.enable({ apis: ["setTimeout"] });
    const toasts = new ToastCommands();
    toasts.Show(Important("Important"));
    toasts.Show(Minor("Minor"));
    Assert.equal(MinorToastMilliseconds, 5_000);
    context.mock.timers.tick(MinorToastMilliseconds - 1);
    Assert.deepEqual(Titles(toasts), ["Important", "Minor"]);
    context.mock.timers.tick(1);
    Assert.deepEqual(Titles(toasts), ["Important"]);
});

await test("new content decides anew whether a toast closes by itself", context => {
    context.mock.timers.enable({ apis: ["setTimeout"] });
    const toasts = new ToastCommands();
    const first = toasts.Show(Minor("First"));
    const second = toasts.Show(Important("Second"));
    context.mock.timers.tick(MinorToastMilliseconds - 1);
    toasts.Replace(first, Important("First, important"));
    toasts.Replace(second, Minor("Second, minor"));
    context.mock.timers.tick(MinorToastMilliseconds - 1);
    Assert.deepEqual(Titles(toasts), ["First, important", "Second, minor"]);
    context.mock.timers.tick(1);
    Assert.deepEqual(Titles(toasts), ["First, important"]);
});

await test("a toast that closes before its time leaves no timer, and new content for it starts none", () => {
    const toasts = new ToastCommands();
    const before = TimerCount();
    const id = toasts.Show(Minor("Closed"));
    toasts.Show(Minor("Pushed out"));
    Assert.equal(TimerCount(), before + 2);
    toasts.Close(id);
    toasts.Replace(id, Minor("Too late"));
    Assert.equal(TimerCount(), before + 1);
    Array.from(Array(MostToasts).keys()).forEach(place => {
        toasts.Show(Important(`Toast ${String(place)}`));
    });
    Assert.equal(TimerCount(), before);
});