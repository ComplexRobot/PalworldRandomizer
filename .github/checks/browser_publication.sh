# Usage: bash .github/checks/browser_publication.sh <record or verify>
# Lists every file under .publish/Browser/wwwroot, sorted by path, with the checksum and size that cksum prints for it.
# record writes that list to .publish/Browser/published-files.txt, which browser-start uploads together with wwwroot as
# the artifact browser-publication. verify, run where that artifact was downloaded to .publish/Browser, fails when the
# list is missing or empty or differs from the files present, and then prints the difference. record fails when
# wwwroot holds no file.
set -euo pipefail
publication=".publish/Browser"
recorded="$publication/published-files.txt"

list() {
    (cd "$publication" && find wwwroot -type f -print0 | LC_ALL=C sort -z | xargs -0 -r cksum)
}

# Prints the number of files in the list, without the spaces that wc pads it with on macOS.
count() {
    wc -l < "$recorded" | tr -d " "
}

record() {
    list > "$recorded"

    if [[ ! -s "$recorded" ]]; then
        echo "::error::The browser publication in $publication/wwwroot holds no file."
        exit 1
    fi
    echo "Listed the $(count) files of the browser publication in $recorded."
}

verify() {
    if [[ ! -s "$recorded" ]]; then
        echo "::error::The browser publication holds no list of its files at $recorded."
        exit 1
    fi

    if ! difference=$(diff "$recorded" <(list) 2>&1); then
        echo "::error::The downloaded browser publication differs from the one browser-start published."
        echo "Lines starting with < are files as published, lines starting with > are files as downloaded:"
        echo "$difference"
        exit 1
    fi
    echo "The browser publication holds the $(count) files that browser-start published, each with the" \
        "same checksum and size."
}

case "${1:-}" in
    record) record ;;
    verify) verify ;;
    *) echo "::error::Usage: bash .github/checks/browser_publication.sh <record or verify>"
        exit 1 ;;
esac
