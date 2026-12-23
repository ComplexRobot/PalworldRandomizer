# Usage: bash .github/checks/unsafe_code_cases.sh, in the job of the rule unsafe-code after the tracked text files are
# listed. Runs the rule on the clean tree and once for each case below, each planted alone in a tracked C# file and
# undone with git before the next, and keeps each run's log apart. A case that must pass exits 0, and a case that must
# fail exits nonzero and prints its line exactly once:
# - the clean tree passes;
# - an unsafe block in a method of LocaleFiles.cs fails at its line;
# - the modifier unsafe on a method of LocaleFiles.cs fails at its line;
# - the modifier unsafe on the class of Texts.cs fails at its line;
# - the word unsafe in a comment, in a string and as the name @unsafe passes.
# Prints each run's log and each case that did not end as it must, and exits 1 when one did not.
set -uo pipefail
cases_folder="$RUNNER_TEMP/unsafe-code-cases"
checked="the rule unsafe-code"
source .github/checks/cases.sh
locales=PalworldRandomizer.Core/Localization/LocaleFiles.cs
texts=PalworldRandomizer.Core/Localization/Texts.cs
planted=("$locales" "$texts")
check_command=(bash .github/checks/csharp_rules.sh unsafe-code)
statement_line="$(line_of "$locales" 'return reader.ReadToEnd();')"
method_line="$(line_of "$locales" 'private static string ReadText(')"
type_line="$(line_of "$texts" 'public sealed class Texts')"

run_planted_case "Clean tree" pass clean
sed -i "${statement_line}s/return .*;/unsafe { & }/" "$locales"
run_planted_case "Unsafe block" fail planted "$locales($statement_line): unsafe"
sed -i "${method_line}s/static/static unsafe/" "$locales"
run_planted_case "Unsafe method" fail planted "$locales($method_line): unsafe"
sed -i "${type_line}s/sealed/sealed unsafe/" "$texts"
run_planted_case "Unsafe type" fail planted "$texts($type_line): unsafe"
sed -i "${statement_line}s/return .*;/string @unsafe = \"unsafe\"; return @unsafe; \/\/ unsafe/" "$locales"
run_planted_case "The word outside of code" pass planted
end_cases "cases of the rule unsafe-code" \
    "Every case of the rule unsafe-code passed or failed as it must, with its line once."
