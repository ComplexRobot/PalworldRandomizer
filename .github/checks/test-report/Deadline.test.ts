import Assert from "node:assert/strict";
import { test } from "node:test";
import { BeforeDeadline } from "./Deadline.ts";

await test("work that ends in time gives its result", async () => {
    Assert.equal(await BeforeDeadline(Promise.resolve("done")), "done");
});

await test("work that never ends gives null once the program ran for four minutes", async context => {
    context.mock.timers.enable({ apis: ["setTimeout"] });
    let result: string | null | undefined;
    const waiting = BeforeDeadline(Promise.withResolvers<string>().promise).then(value => {
        result = value;
    });
    context.mock.timers.tick(180_000);
    await Promise.resolve();
    Assert.equal(result, undefined);
    context.mock.timers.tick(60_000);
    await waiting;
    Assert.equal(result, null);
});

await test("work that fails before the deadline fails the wait", async () => {
    await Assert.rejects(BeforeDeadline(Promise.reject(new Error("no browser"))), /no browser/);
});