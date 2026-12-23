# Usage: bash .github/checks/one_type_per_file_cases.sh, in the job of the rule one-type-per-file after the tracked text
# files are listed. Runs the rule on the clean tree and once for each case below, each planted alone in TexturePng.cs
# and undone with git before the next, and keeps each run's log apart. A case that must pass exits 0, and a case that
# must fail exits nonzero and prints its line exactly once:
# - the clean tree passes;
# - a type with another name than the file fails at its line;
# - a second type fails at its line;
# - a type inside the type of the file passes;
# - the file without a type passes;
# - the file without a type and under a name in snake_case, which the list of files then holds, fails.
# Prints each run's log and each case that did not end as it must, and exits 1 when one did not.
set -uo pipefail
cases_folder="$RUNNER_TEMP/one-type-per-file-cases"
checked="the rule one-type-per-file"
source .github/checks/cases.sh
texture=PalworldRandomizer.Core/Serializer/TexturePng.cs
renamed=PalworldRandomizer.Core/Serializer/texture_png.cs
list="$RUNNER_TEMP/files.txt"
planted=("$texture")
check_command=(bash .github/checks/csharp_rules.sh one-type-per-file)
type_line="$(line_of "$texture" 'public static class TexturePng')"

run_planted_case "Clean tree" pass clean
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
end_cases "cases of the rule one-type-per-file" \
    "Every case of the rule one-type-per-file passed or failed as it must, with its line once."
