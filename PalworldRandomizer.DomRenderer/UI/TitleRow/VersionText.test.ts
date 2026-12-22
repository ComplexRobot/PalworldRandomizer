import Assert from "node:assert/strict";
import { test } from "node:test";
import { VersionText } from "./VersionText.ts";

await test("a version ends before its first plus sign, and one without a plus sign shows whole", () => {
    Assert.equal(VersionText("1.2.3-test+0123abcd"), "1.2.3-test");
    Assert.equal(VersionText("1.2.3+01+23"), "1.2.3");
    Assert.equal(VersionText("1.2.3-test"), "1.2.3-test");
});