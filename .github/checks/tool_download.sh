# Sourced by the scripts that take a tool from its releases on GitHub.

# Downloads the file at the URL in the first argument to the path in the third one. Fails when the SHA-256 of the file
# is not the second argument.
download() {
    curl --silent --show-error --fail --location --retry 5 --retry-all-errors --output "$3" "$1"
    echo "$2  $3" | sha256sum --check
}
