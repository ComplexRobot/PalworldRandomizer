# Usage: bash .github/checks/csharp_rules_cases.sh, in the C# rules job after the tracked text files are listed. The
# step before it runs every rule on the clean tree. Runs one rule for each case below, planted alone in a tracked C#
# file and undone with git before the next, and keeps each run's log apart. A case that must pass exits 0, and a case
# that must fail exits nonzero and prints its line exactly once.
# - one-type-per-file: a type with another name than the file fails at its line, a second type fails at its line, a type
#     inside the type of the file passes, the file without a type passes, and the file without a type and under a name
#     in snake_case, which the list of files then holds, fails.
# - unsafe-code: an unsafe block, the modifier unsafe on a method and on a class each fail at their line, and the word
#     unsafe in a comment, in a string and as the name @unsafe passes.
# - suppressions: a #pragma warning disable fails at its line with an ID and without one, and so do a SuppressMessage
#     attribute and an UnconditionalSuppressMessage attribute with its full name. A #pragma warning restore and the
#     words in a comment pass.
# - coalesce-shift-attribute-placement: a ?? moved to the end of the wrapped line of a declaration fails at that line,
#     and so does a + moved to the end of a wrapped line of an attribute argument, where RCS0027 raises nothing.
# Prints each run's log and each case that did not end as it must, and exits 1 when one did not.
set -uo pipefail
cases_folder="$RUNNER_TEMP/csharp-rules-cases"
source .github/checks/cases.sh
texture=PalworldRandomizer.Core/Serializer/TexturePng.cs
renamed=PalworldRandomizer.Core/Serializer/texture_png.cs
source=PalworldRandomizer.Core/Serializer/StreamSource.cs
patterns=PalworldRandomizer.Core/PalworldDefinitions/NamePatterns.cs
planted=("$texture" "$source" "$patterns")
list="$RUNNER_TEMP/files.txt"
type_line="$(line_of "$texture" 'public static class TexturePng')"
method_line="$(line_of "$texture" 'public static byte[] Encode(')"
statement_line="$(line_of "$texture" 'return png.ToArray();')"
source_line="$(line_of "$source" 'public sealed class StreamSource')"

# Has the cases after it run the rule in the argument.
judge_with() {
    checked="the rule $1"
    check_command=(bash .github/checks/csharp_rules.sh "$1")
}

judge_with one-type-per-file
sed -i "${type_line}s/TexturePng/TextureFile/" "$texture"
run_planted_case "Type with another name" fail planted "$texture($type_line): the type TextureFile"
printf '\n\ninternal static class OtherTexture;' >> "$texture"
second_line="$(line_of "$texture" 'class OtherTexture')"
run_planted_case "Second type" fail planted "$texture($second_line): 2 top-level types"
sed -i "${type_line}a private static class OtherTexture;" "$texture"
run_planted_case "Nested type" pass planted
echo '// The file holds no type.' > "$texture"
run_planted_case "No type" pass planted
cp "$list" "$cases_folder/files.txt"
rm "$texture"
echo '// The file holds no type.' > "$renamed"
sed -z -i "s|^$texture\$|$renamed|" "$list"
run_planted_case "No type in snake case" fail planted "$renamed: no top-level type"
rm "$renamed"
cp "$cases_folder/files.txt" "$list"

judge_with unsafe-code
sed -i "${statement_line}s/return .*;/unsafe { & }/" "$texture"
run_planted_case "Unsafe block" fail planted "$texture($statement_line): unsafe"
sed -i "${method_line}s/static/static unsafe/" "$texture"
run_planted_case "Unsafe method" fail planted "$texture($method_line): unsafe"
sed -i "${source_line}s/sealed/sealed unsafe/" "$source"
run_planted_case "Unsafe type" fail planted "$source($source_line): unsafe"
sed -i "${statement_line}s/return .*;/byte[] @unsafe = \"unsafe\"u8.ToArray(); return @unsafe; \/\/ unsafe/" "$texture"
run_planted_case "The word unsafe outside of code" pass planted

judge_with suppressions
sed -i "${type_line}i #pragma warning disable CS0168" "$texture"
run_planted_case "Pragma for one ID" fail planted "$texture($type_line): #pragma warning disable CS0168"
sed -i "${statement_line}i #pragma warning disable" "$texture"
run_planted_case "Pragma for every ID" fail planted "$texture($statement_line): #pragma warning disable"
sed -i "${type_line}i [SuppressMessage(\"Usage\", \"CA2201\")]" "$texture"
run_planted_case "Attribute on a type" fail planted "$texture($type_line): SuppressMessage(\"Usage\", \"CA2201\")"
attribute='System.Diagnostics.CodeAnalysis.UnconditionalSuppressMessageAttribute("Trimming", "IL2026")'
sed -i "${method_line}i [$attribute]" "$texture"
run_planted_case "Attribute with its full name on a method" fail planted "$texture($method_line): $attribute"
sed -i -e "${type_line}i #pragma warning restore CS0168" \
    -e "${type_line}i // #pragma warning disable CS0168 [SuppressMessage]" "$texture"
run_planted_case "Pragma that restores a warning" pass planted

judge_with coalesce-shift-attribute-placement
placement="at the end of a line or on a line of its own, above its right operand"
texture_line="$(line_of "$texture" ' = texture.GetFirstMip()')"
patterns_line="$(line_of "$patterns" '"^(?<prefix>(RAID')"
sed -i -e "${texture_line}s/\$/ ??/" -e "$((texture_line + 1))s/?? //" "$texture"
run_planted_case "Coalesce at the end of a wrapped line" fail planted "$texture($texture_line): ?? $placement"
sed -i -e "${patterns_line}s/\$/ +/" -e "$((patterns_line + 1))s/+ //" "$patterns"
run_planted_case "Plus at the end of a wrapped line in an attribute argument" fail planted \
    "$patterns($patterns_line): + $placement"
end_cases "cases of the C# rules" "Every case of the C# rules passed or failed as it must, with its line once."
