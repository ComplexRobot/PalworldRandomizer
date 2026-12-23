# Usage: bash .github/checks/unsafe_code_cases.sh, in the job of the rule unsafe-code after the tracked text files are
# listed. Runs the rule on the clean tree and once for each case below, each planted alone in a tracked C# file and
# undone with git before the next, and keeps each run's log apart. A case that must pass exits 0, and a case that must
# fail exits nonzero and prints its line exactly once:
# - the clean tree passes;
# - an unsafe block in a method of TexturePng.cs fails at its line;
# - the modifier unsafe on a method of TexturePng.cs fails at its line;
# - the modifier unsafe on the class of StreamSource.cs fails at its line;
# - the word unsafe in a comment, in a string and as the name @unsafe passes.
# Prints each run's log and each case that did not end as it must, and exits 1 when one did not.
set -uo pipefail
cases_folder="$RUNNER_TEMP/unsafe-code-cases"
checked="the rule unsafe-code"
source .github/checks/cases.sh
texture=PalworldRandomizer.Core/Serializer/TexturePng.cs
source=PalworldRandomizer.Core/Serializer/StreamSource.cs
planted=("$texture" "$source")
check_command=(bash .github/checks/csharp_rules.sh unsafe-code)
statement_line="$(line_of "$texture" 'return png.ToArray();')"
method_line="$(line_of "$texture" 'public static byte[] Encode(')"
type_line="$(line_of "$source" 'public sealed class StreamSource')"

run_planted_case "Clean tree" pass clean
sed -i "${statement_line}s/return .*;/unsafe { & }/" "$texture"
run_planted_case "Unsafe block" fail planted "$texture($statement_line): unsafe"
sed -i "${method_line}s/static/static unsafe/" "$texture"
run_planted_case "Unsafe method" fail planted "$texture($method_line): unsafe"
sed -i "${type_line}s/sealed/sealed unsafe/" "$source"
run_planted_case "Unsafe type" fail planted "$source($type_line): unsafe"
sed -i "${statement_line}s/return .*;/byte[] @unsafe = \"unsafe\"u8.ToArray(); return @unsafe; \/\/ unsafe/" "$texture"
run_planted_case "The word outside of code" pass planted
end_cases "cases of the rule unsafe-code" \
    "Every case of the rule unsafe-code passed or failed as it must, with its line once."
