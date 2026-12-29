import Assert from "node:assert/strict";
import { test } from "node:test";
import { MatchesSearch } from "./MatchesSearch.ts";

/** Asserts that each of the searches finds the text. */
function AssertFinds(text: string, searches: readonly string[]): void {
    searches.forEach(search => {
        Assert.ok(MatchesSearch(search)(text), `"${search}" finds "${text}"`);
    });
}

await test("a small i and a capital I with a dot find each other", () => {
    AssertFinds("\u0130zmir", ["izmir", "\u0130zmir", "\u0130ZM\u0130R", "i\u0307zmir"]);
    AssertFinds("izmir", ["\u0130zmir", "\u0130ZM\u0130R"]);
});

await test("Turkish capitals and small letters find each other, also those of an i without a dot", () => {
    AssertFinds("Yald\u0131z \u0130zi", ["YALDIZ \u0130Z\u0130", "yald\u0131z izi", "yaldiz"]);
    AssertFinds("YALDIZ", ["yald\u0131z", "yaldiz"]);
});

await test("letters with other signs stay different from those without", () => {
    Assert.equal(MatchesSearch("nandu")("\u00D1and\u00FA"), false);
    AssertFinds("\u00D1and\u00FA", ["\u00F1AND\u00DA"]);
});

await test("a usual space and a space of another kind find each other", () => {
    ["\u00A0", "\u202F", "\u3000"].forEach(space => {
        AssertFinds(`Pal${space}: Test`, ["pal : test", `pal${space}:`, ` pal :${space}`]);
        AssertFinds("Pal : Test", [`pal${space}: test`]);
    });
    Assert.equal(MatchesSearch("p al")("Pal"), false);
    Assert.equal(MatchesSearch("pal:")("Pal\u00A0: Test"), false);
});