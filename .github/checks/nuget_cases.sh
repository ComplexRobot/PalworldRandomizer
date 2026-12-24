# Sourced by nuget_faults_cases.sh and nuget_licenses_cases.sh after csharp_project_list.sh. Sets versions to the file
# that sets the version of each package.
versions=Directory.Packages.props

# Adds the package in the second argument, in the version in the third, to the project in the first, before its first
# reference. The fourth argument holds further attributes of the package.
add_package() {
    sed -i -E "0,/<(Package|Project)Reference /s||<PackageReference Include=\"$2\"${4:-} />\n        &|" "$1"
    sed -i "0,/<PackageVersion /s||<PackageVersion Include=\"$2\" Version=\"$3\" />\n        &|" "$versions"
}
