import Assert from "node:assert/strict";
import { test } from "node:test";
import { ObstacleOf, ReloadIsolated } from "../Browser/PageIsolation.ts";

await test("a page to which the browser offers no service workers is told as not isolated", async () => {
    Assert.equal(await ReloadIsolated().catch(ObstacleOf), "NotIsolated");
});

await test("a service worker that is not active after 15 seconds is told as late", async context => {
    context.mock.timers.enable({ apis: ["setTimeout"] });
    Object.defineProperty(globalThis, "history", { value: { state: null } });
    Object.defineProperty(navigator, "serviceWorker", { value: { register: () => new Promise(() => undefined) } });
    const obstacle = ReloadIsolated().catch(ObstacleOf);
    context.mock.timers.tick(15_000);
    Assert.equal(await obstacle, "WorkerLate");
});