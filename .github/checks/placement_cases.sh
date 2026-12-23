# Usage: bash .github/checks/placement_cases.sh, in the job of the rule coalesce-shift-attribute-placement after the
# tracked text files are listed. Runs the rule on the clean tree and once for each case below, each planted alone in a
# tracked C# file and undone with git before the next, and keeps each run's log apart. A case that must pass exits 0,
# and a case that must fail exits nonzero and prints its line exactly once:
# - the clean tree passes;
# - a ?? moved to the end of the wrapped line of a declaration in TexturePng.cs fails at that line;
# - a + moved to the end of a wrapped line of the GeneratedRegex attribute argument in NamePatterns.cs fails at that
#     line, where RCS0027 raises nothing.
# Prints each run's log and each case that did not end as it must, and exits 1 when one did not.
set -uo pipefail
cases_folder="$RUNNER_TEMP/placement-cases"
checked="the rule coalesce-shift-attribute-placement"
source .github/checks/cases.sh
texture=PalworldRandomizer.Core/Serializer/TexturePng.cs
patterns=PalworldRandomizer.Core/PalworldDefinitions/NamePatterns.cs
planted=("$texture" "$patterns")
check_command=(bash .github/checks/csharp_rules.sh coalesce-shift-attribute-placement)
placement="at the end of a line or on a line of its own, above its right operand"
texture_line="$(line_of "$texture" ' = texture.GetFirstMip()')"
patterns_line="$(line_of "$patterns" '"^(?<prefix>(RAID')"

run_planted_case "Clean tree" pass clean
sed -i -e "${texture_line}s/\$/ ??/" -e "$((texture_line + 1))s/?? //" "$texture"
run_planted_case "Coalesce at the end of a wrapped line" fail planted "$texture($texture_line): ?? $placement"
sed -i -e "${patterns_line}s/\$/ +/" -e "$((patterns_line + 1))s/+ //" "$patterns"
run_planted_case "Plus at the end of a wrapped line in an attribute argument" fail planted \
    "$patterns($patterns_line): + $placement"
end_cases "cases of the rule coalesce-shift-attribute-placement" \
    "Every case of the rule coalesce-shift-attribute-placement passed or failed as it must, with its line once."
