# Sourced by npm_faults.sh, nuget_faults.sh and crate_faults.sh, for the warning that they print.

# Prints one warning annotation for each different line of the input, which names a library, its version and a known
# fault of it. The first argument says what the library is, and the second is the file that sets its version.
warn_of_faults() {
    sort -u | sed "s|^|::warning file=$2,title=Known fault in $1::|"
}
