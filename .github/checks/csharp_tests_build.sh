# Usage: bash .github/checks/csharp_tests_build.sh <restore or publish>
# Builds the C# tests into the folder from which logic-tests/CSharpTests.ts runs them. Compiles the code for the
# processor too, which would take most of the time of the tests. The job of the generated files lints the same code.
# restore only downloads the packages that publish needs, as download.sh says.
set -euo pipefail
options=(.github/checks/csharp-tests/CSharpTests.csproj -p:WithHost=false -p:PublishReadyToRun=true
    --runtime linux-x64 --disable-build-servers)

case "$1" in
    restore) bash .github/checks/download.sh dotnet restore "${options[@]}" ;;
    publish)
        dotnet publish "${options[@]}" -p:RunAnalyzers=false --no-self-contained --output .build/csharp-tests
        ;;
    *)
        echo "::error::Usage: bash .github/checks/csharp_tests_build.sh <restore or publish>"
        exit 1
        ;;
esac
