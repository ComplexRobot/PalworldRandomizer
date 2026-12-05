set -euo pipefail
tmp=$(cygpath -u "$RUNNER_TEMP")
git -c core.quotepath=off ls-files > "$tmp/files.txt"
echo "$(wc -l < "$tmp/files.txt") tracked files:"
cat "$tmp/files.txt"
