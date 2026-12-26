# Usage: bash .github/checks/publish_profiles_cases.sh
# Runs publish_profiles.py once for each case below, in a folder of the case's own under
# $RUNNER_TEMP/publish-profiles-cases that holds one publish profile and the files.txt that lists it, and keeps each
# run's log apart. A profile fails without PublishProtocol and with a property in its folder, and passes otherwise. Each
# case prints each line it names exactly once. Prints each run's log and each case that did not end as it must, and
# exits 1 when there was one.
set -uo pipefail
check="$PWD/.github/checks/publish_profiles.py"
cases_folder="$RUNNER_TEMP/publish-profiles-cases"
checked=publish_profiles.py
rm -rf "$cases_folder"
source .github/checks/cases.sh

# Plants a publish profile that sets PublishSingleFile and the values in the third argument, for the case named in the
# first argument, and runs it with the further arguments, as judge_run takes them.
profile_case() {
    local name="$1" expected="$2" values="<PublishSingleFile>true</PublishSingleFile>$3" folder check_command log status
    shift 3
    folder="$(case_path "$name")"
    mkdir -p "$folder"
    echo "<Project><PropertyGroup>$values</PropertyGroup></Project>" > "$folder/Case.pubxml"
    printf 'Case.pubxml\0' > "$folder/files.txt"
    check_command=(run_in "$folder" env RUNNER_TEMP="$folder" python -B "$check")
    judge_run "$name" "$expected" "$@"
}

profile_case "Profile that sets what it needs" pass "<PublishProtocol>FileSystem</PublishProtocol>" \
    "1 publish profiles checked."
profile_case "Profile without its protocol and with a property" fail "<PublishDir>\$(PublishFolder)Case</PublishDir>" \
    "::error::2 values of publish profiles with which Visual Studio publishes wrongly" \
    "Case.pubxml: PublishProtocol is not FileSystem" "Case.pubxml: PublishDir names a property"
end_cases "cases of publish_profiles.py" \
    "Every case of publish_profiles.py passed or failed as it must, with each of its lines once."
