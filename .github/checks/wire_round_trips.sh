# Usage: bash .github/checks/wire_round_trips.sh, in the Windows build job after the solution is built, which installs
# the npm packages of PalworldRandomizer.DomRenderer.
# Runs the round trips of the messages between presentation and the TypeScript renderer through the folder
# wire-exchange of the runner's temporary folder, which it empties first. Three steps follow each other, and a failure
# of any stops the script: the C# test that writes updates and decisions, the TypeScript tests of the message types,
# which read them, check malformed and stale messages and write reports and queries, and the C# test that reads those.
# typescript_tests.sh runs the TypeScript tests of the folder WireTests.
set -euo pipefail
temp="$RUNNER_TEMP"
exchange="$temp/wire-exchange"
tests=.github/checks/services-tests/ServicesTests.csproj
fixture=ServicesTests.WireExchangeTests
rm -rf "$exchange"
mkdir -p "$exchange"
export WIRE_EXCHANGE="$exchange"

# Runs the test of the C# fixture WireExchangeTests that the first argument names.
exchange_test() {
    dotnet test "$tests" --filter "FullyQualifiedName=$fixture.$1" -- RunConfiguration.TreatNoTestsAsError=true
}

exchange_test WritesUpdatesAndDecisionsForTheRenderer
bash .github/checks/typescript_tests.sh WireTests
exchange_test TakesTheReportsAndQueriesOfTheRenderer
