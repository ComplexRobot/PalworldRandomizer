# Usage: bash .github/checks/csharp_tests_build.sh
# Builds the C# tests into the folder from which logic-tests/CSharpTests.ts runs them. Compiles the code for the
# processor too, which would take most of the time of the tests. The job of the generated files lints the same code.
set -euo pipefail
dotnet publish .github/checks/csharp-tests/CSharpTests.csproj -p:WithHost=false -p:RunAnalyzers=false \
    --runtime linux-x64 --no-self-contained -p:PublishReadyToRun=true --disable-build-servers \
    --output .build/csharp-tests
