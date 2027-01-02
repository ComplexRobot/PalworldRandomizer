import Assert from "node:assert/strict";
import { test } from "node:test";
import { ReadCSharpResults } from "./ReadCSharpResults.ts";

/** What dotnet test writes about a test with a case that failed, a test that was left out and one that passed. */
const _results = `<TestRun><Results>
    <UnitTestResult testId="1" testName="Reads(&quot;a&quot;)" outcome="Passed" duration="0" />
    <UnitTestResult testId="2" testName="Reads(&quot;b&quot;)" outcome="Failed"><Output><ErrorInfo>
        <Message>1 &lt; 2 &amp;amp; 3</Message><StackTrace>at Reads</StackTrace>
    </ErrorInfo></Output></UnitTestResult>
    <UnitTestResult testId="3" testName="Waits" outcome="NotExecuted" />
    <UnitTestResult testId="4" testName="Waits" outcome="Passed" />
</Results><TestDefinitions>
    <UnitTest name="Reads(&quot;a&quot;)" id="1"><TestMethod className="Tests.A" name="Reads" /></UnitTest>
    <UnitTest name="Reads(&quot;b&quot;)" id="2"><TestMethod className="Tests.A" name="Reads" /></UnitTest>
    <UnitTest name="Waits" id="3"><TestMethod className="Tests.A" name="Waits" /></UnitTest>
    <UnitTest name="Waits" id="4"><TestMethod className="Tests.B" name="Waits" /></UnitTest>
</TestDefinitions><ResultSummary outcome="Failed"><RunInfos>
    <RunInfo computerName="a" outcome="Warning"><Text>A warning.</Text></RunInfo>
    <RunInfo computerName="a" outcome="Error"><Text>The test host crashed.</Text></RunInfo>
</RunInfos></ResultSummary></TestRun>`;

await test("a test fails with the case that failed, and one that did not run counts as failed", () => {
    const { Failures: failures, Abort: abort } = ReadCSharpResults(_results);
    Assert.equal(abort, "The test host crashed.");
    Assert.deepEqual([...failures], [
        ["Tests.A.Reads", "Reads(\"b\")\n1 < 2 &amp; 3\nat Reads"],
        ["Tests.A.Waits", "Waits\n\n"],
        ["Tests.B.Waits", null],
    ]);
});