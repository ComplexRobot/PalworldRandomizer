# Usage: bash .github/checks/spelling.sh, after the tracked text files are listed and with typos from PyPI in the folder
# that PYTHONPATH names.
# Fails on each misspelling and each word of another English than the American one that typos finds in the names and the
# text of the files of files.txt, with the settings in Spelling.toml. That file is left out, because it holds such
# words. typos itself leaves out the lockfiles. Fails also when typos reads no file.
set -euo pipefail
settings=.github/checks/Spelling.toml
list="$RUNNER_TEMP/spelling-files.txt"
typos=("$PYTHONPATH/bin/typos" --config "$settings" --file-list "$list" --force-exclude)
tr '\0' '\n' < "$RUNNER_TEMP/files.txt" | grep -v -F -x "$settings" > "$list"
count="$("${typos[@]}" --files | wc -l)"

if [ "$count" -eq 0 ]; then
    echo "::error::typos reads no file"
    exit 1
fi

if ! "${typos[@]}" --format brief; then
    echo "::error::typos finds misspellings. Correct each, or add a word that is right to $settings."
    exit 1
fi

echo "typos finds no misspelling in $count files."
