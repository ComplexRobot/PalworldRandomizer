# Usage: bash .github/checks/desktop_base_download_cases.sh
# Runs desktop_base_download.sh once for each case below in a repo of the cases' own, with a gh of their own. That gh
# knows three commits of the base branch and a run for each commit that the case names, and its download makes the app.
# Prints each run's log and each case that did not end as it must, and exits 1 when there was one.
set -uo pipefail
cases_folder="$RUNNER_TEMP/base-download-cases"
checked=desktop_base_download.sh
script="$PWD/.github/checks/desktop_base_download.sh"
rm -rf "$cases_folder"
source .github/checks/cases.sh
mkdir "$cases_folder/bin" "$cases_folder/repo"
cat > "$cases_folder/bin/gh" << 'END'
#!/usr/bin/env bash
# Prints what the script reads from the answer of GitHub, or makes the app.
case "$*" in
    *"/commits?"*) printf '%s\n' "newest $BASE_TREE" "middle middle-tree" "oldest oldest-tree" ;;
    *"/artifacts?name="*) [[ -z "$BUILT" || "$2" != *"-$BUILT" ]] || echo 7 ;;
    "run download 7 "*) mkdir -p "${@: -1}" && touch "${@: -1}/App" ;;
    *) exit 1 ;;
esac
END
chmod +x "$cases_folder/bin/gh"
export PATH="$cases_folder/bin:$PATH" GITHUB_REPOSITORY=owner/repo ImageOS=system ImageVersion=1
cd "$cases_folder/repo" || exit 1
git init --quiet
author=(-c user.name=Cases -c user.email=cases@localhost)
echo base > file.txt
git add file.txt
git "${author[@]}" commit --quiet -m base
echo head > file.txt
git "${author[@]}" commit --quiet -a -m head
BASE_TREE=$(git rev-parse "HEAD^1^{tree}")
export BASE_TREE

# Runs the case named in the first argument, in which a run built the app of the tree in the second. The app must be
# there and come from the commit in the third argument, or be missing when that is empty. The log must hold each further
# argument once as a line.
run_case() {
    local name="$1" built="$2" expected="$3" folder log status commit=""
    shift 3
    folder="$(case_path "$name")"
    export BUILT="$built" GITHUB_OUTPUT="$folder.output"
    run_logged "$name" bash "$script" "$folder"
    check_exit "$name" pass
    check_lines "$name" "$@"

    if [[ -f "$folder/App" && -f "$folder.commit" ]] && grep -qx "found=yes" "$GITHUB_OUTPUT"; then
        commit=$(< "$folder.commit")
    fi

    if [[ "$commit" != "$expected" ]]; then
        fail "$name: the app comes from \"$commit\", not from \"$expected\""
    fi
}

names=desktop-app-system-1
run_case "An app of the base commit" "$BASE_TREE" newest \
    "Downloaded the app of commit newest, $names-$BASE_TREE, from run 7."
run_case "An app of an earlier commit alone" middle-tree middle \
    "No run holds the app of commit newest as $names-$BASE_TREE." \
    "Downloaded the app of commit middle, $names-middle-tree, from run 7."
run_case "No app" "" "" \
    "No run holds the app of commit oldest as $names-oldest-tree." \
    "None of these commits has an app."

end_cases "cases of desktop_base_download.sh" "Every case of desktop_base_download.sh took the app that it must."
