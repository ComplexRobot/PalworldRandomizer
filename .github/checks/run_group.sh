# Usage: bash .github/checks/run_group.sh <group> <command>, in a checkout in a job of tests.yml that can start without
# the group, or in a folder of it.
# Runs the command, which belongs to the tests of the group, unless LEFT_OUT names the group. LEFT_OUT holds the groups
# whose result the pull request cannot change, each in brackets, as test_groups.py decided.
#
# The command runs without the files that the group does not use by TestGroups.gitattributes, so that a wrong line there
# makes it fail, and files.txt lists only the text files that stay. The removal is a commit, because the cases undo
# their faults by a return to the last one. After the command every tracked file is back as it was, new files stay, such
# as installed packages, and files.txt stays as short as it was for the command.
set -euo pipefail
group="$1"
shift

if [[ "$LEFT_OUT" == *"[$group]"* ]]; then
    echo "Left out: the log of the job Choice of the tests names the files that would have run the tests of $group."
    exit
fi

folder="$PWD"
full=$(git rev-parse HEAD)
cd "$(git rev-parse --show-toplevel)"
trap 'git reset -q --hard "$full"' EXIT
python3 -B .github/checks/test_groups.py remove "$group"
git -c user.name=Checks -c user.email=checks@example.invalid commit -q --allow-empty -m "Files of $group"
bash .github/checks/text_list.sh
cd "$folder"
"$@"
