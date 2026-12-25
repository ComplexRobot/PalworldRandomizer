# Usage: bash .github/checks/text_format.sh, after the tracked text files are listed and with the EditorConfig package
# from PyPI on the PYTHONPATH.
# Holds each file of files.txt to its settings in .editorconfig. editorconfig-checker judges the length of the lines,
# the white space at their ends, their indentation, the line endings, the byte order mark and the line break at the end
# of a file. Fails when its download is not the file with the checksum below. Fails also
# - when text_settings.py finds a file without a setting that the tool needs, because the tool then judges nothing;
# - when the tool leaves out a file that is not empty;
# - on a tab or a carriage return anywhere in a file, because the tool looks for a tab only in the indentation and for a
#     carriage return only at the end of a line;
# - on a comment that switches the tool off.
# Runs each of these checks, whatever the ones before it found.
set -euo pipefail
source .github/checks/tool_download.sh
release=https://github.com/editorconfig-checker/editorconfig-checker/releases/download/v4.1.0
archive=editorconfig-checker-linux-amd64.tar.gz
checksum=2f83e123eaa339172d06548ed726a969d774965b4ddc76cad314959080c2337e
folder="$RUNNER_TEMP/editorconfig-checker"
tool="$folder/editorconfig-checker"
settings="$folder/settings.json"
files="$RUNNER_TEMP/files.txt"
failed=0

# Prints the argument as an error annotation and has the script fail at its end.
report() {
    echo "::error::$1"
    failed=1
}

# Runs the tool on the files of files.txt with the arguments.
run_tool() {
    xargs -0 "$tool" -config "$settings" -format github-actions "$@" < "$files"
}

if [ ! -x "$tool" ]; then
    mkdir -p "$folder"
    download "$release/$archive" "$checksum" "$folder/$archive"
    tar -xzf "$folder/$archive" -C "$folder" editorconfig-checker
fi

# The tool takes its settings from here alone and not from a .editorconfig-checker.json of the repo. Without its own
# list of files to leave out, it judges the lockfiles too.
echo '{"IgnoreDefaults": true}' > "$settings"

if ! python -B .github/checks/text_settings.py; then
    failed=1
fi

if ! diff <(xargs -0 grep -l '' < "$files" | sort) <(run_tool -dry-run | sort); then
    report "editorconfig-checker leaves out the files above that start with <."
fi

status=0
git grep -n -P '[\t\r]|editorconfig-checker-[d]isable' -- ':(attr:text)' || status=$?

# git grep exits 1 when it finds nothing.
if [ "$status" -ne 1 ]; then
    report "The lines above hold a tab, a carriage return or a comment that switches editorconfig-checker off."
fi

if ! run_tool; then
    report "editorconfig-checker finds the lines and files above that break their settings in .editorconfig."
fi

if [ "$failed" -eq 0 ]; then
    echo "Every text file keeps to its settings in .editorconfig."
fi

exit "$failed"
