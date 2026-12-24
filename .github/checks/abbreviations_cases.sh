# Usage: bash .github/checks/abbreviations_cases.sh, in the C# rules job after the tracked text files are listed. Runs
# the rule on the clean tree and once for each case below, each planted alone at the end of a tracked C# file and undone
# with git before the next, and keeps each run's log apart. A case that must pass exits 0, and a case that must fail
# exits nonzero and prints its line exactly once:
# - the clean tree passes;
# - a type, an interface, a method, a parameter, a property and an enum member with an abbreviation in the wrong case
#     fail;
# - names with their abbreviations in the right case pass, also after the I of an interface and the T of a type
#     parameter, and so does a member that overrides one with a name of the library.
# Prints each run's log and each case that did not end as it must, and exits 1 when one did not.
set -uo pipefail
cases_folder="$RUNNER_TEMP/abbreviations-cases"
checked="the rule abbreviations"
source .github/checks/cases.sh
file=PalworldRandomizer.Core/Serializer/TexturePng.cs
planted=("$file")
check_command=(bash .github/checks/csharp_rules.sh abbreviations)

# Adds the line of C# in the second argument to the file and runs it as a failing case that reports the declaration in
# the first argument.
wrong_case() {
    local line
    printf '\n%s\n' "$2" >> "$file"
    line="$(line_of "$file" "$2")"
    run_planted_case "$1" fail planted "$file($line): $1"
}

# Adds the line of C# in the second argument to the file and runs it as a passing case with the name in the first.
right_case() {
    printf '\n%s\n' "$2" >> "$file"
    run_planted_case "$1" pass planted
}

run_planted_case "Clean tree" pass clean
wrong_case "type HTMLPart" "class HTMLPart;"
wrong_case "interface IHTMLPart" "interface IHTMLPart;"
wrong_case "method ReadID" "interface IPart { void ReadID(); }"
wrong_case "parameter uiID" "interface IPart { void Read(int uiID); }"
wrong_case "property NPCID" "interface IPart { int NPCID { get; } }"
wrong_case "enum member MacOs" "enum Planted { MacOs }"
right_case "Abbreviations in the right case" "interface IUIPart<TUIKind> { void ReadId(int uiColor, int htmlTag); }"
right_case "Name of a library in an override" "class Part : Base { public override int ReadXML() => 1; }"
end_cases "cases of the rule abbreviations" \
    "Every case of the rule abbreviations passed or failed as it must, with its line once."
