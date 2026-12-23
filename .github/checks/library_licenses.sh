# Sourced by nuget_licenses.sh and npm_licenses.sh, for what both do. The list of licenses that a library may have
# stands once, in PalworldRandomizer.Tauri/deny.toml, where cargo-deny reads it for the crates.
license_list=PalworldRandomizer.Tauri/deny.toml
network_fault="ENOTFOUND|EAI_AGAIN|ECONNREFUSED|ECONNRESET|ETIMEDOUT|ENETUNREACH|EHOSTUNREACH|socket hang up"
network_fault+="|code E5[0-9][0-9]|Connection refused|Connection reset|Name or service not known"
network_fault+="|Resource temporarily unavailable|timed out|does not indicate success: 5"

# Prints the licenses on the list as a JSON array.
allowed_licenses() {
    python -c "import json, sys, tomllib; print(json.dumps(tomllib.load(sys.stdin.buffer)['licenses']['allow']))" \
        < "$license_list"
}

# Runs the command after the first argument, which fetches what the first argument names, and prints its output when
# it fails. When a network fault or a fault of the server kept it from that, which its output shows by the words that
# network_fault matches, prints a warning annotation and ends the script with success. Any other cause fails.
fetch() {
    local what="$1" log="$RUNNER_TEMP/fetch.log"
    shift

    if ! "$@" > "$log" 2>&1; then
        cat "$log"

        if grep -qE "$network_fault" "$log"; then
            echo "::warning::A network fault kept this run from $what. It judged no license of them."
            exit 0
        fi

        echo "::error::This run could not fetch $what."
        exit 1
    fi
}

# Prints an error annotation for each different line of the input, which names a library, its version and its license,
# and fails when it holds one. The first argument says what the library is, and the second is the file that sets its
# version.
refuse() {
    local refused
    refused="$(sort -u)"

    if [[ -n "$refused" ]]; then
        sed "s|^|::error file=$2,title=License of $1::|; s|$|, which is not on the list in $license_list.|" \
            <<< "$refused"
        return 1
    fi
}
