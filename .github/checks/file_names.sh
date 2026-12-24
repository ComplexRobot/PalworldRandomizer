# Usage: bash .github/checks/file_names.sh, in a checkout without the output of a build. Downloads ls-lint and checks
# the names of the files and folders with the settings in FileNames.yml. Fails when the download is not the file with
# the checksum below.
set -euo pipefail
release=https://github.com/loeffel-io/ls-lint/releases/download/v2.3.2/ls-lint-linux-amd64
checksum=571e382a0908fd22393869fd0dff575e6f17a6130211930fc43b37a1e0630068
tool="$RUNNER_TEMP/ls-lint"
curl --silent --show-error --fail --location --retry 5 --retry-all-errors --output "$tool" "$release"
echo "$checksum  $tool" | sha256sum --check
chmod +x "$tool"
"$tool" --config .github/checks/FileNames.yml
echo "Every file and folder has a name in the casing of its kind."
