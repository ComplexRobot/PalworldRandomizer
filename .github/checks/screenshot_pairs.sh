# Usage: bash .github/checks/screenshot_pairs.sh <folder> <output folder>
# Trial of #161 only: for each subfolder of the folder, which holds the screenshots of one desktop-start job and the
# name of that job in label.txt, puts the screenshot of the old Avalonia app and of the Electron host in each state,
# start being the screenshot of each app's start check, side by side in one PNG under the output folder. Titles it
# with the job's name, the state and the screen size of both pictures, which are kept at their size. Needs ImageMagick
# and the DejaVu fonts.
set -euo pipefail
shopt -s extglob
mkdir -p "$2"

for job in "$1"/*/; do
    label=$(< "$job/label.txt")

    for state in start started wrapped-tabs language-menu; do
        suffix="-$state"

        if [[ "$state" == start ]]; then
            suffix=""
        fi

        old=("$job"avalonia-+([[:alnum:]])"$suffix".png)
        new=("$job"electron-+([[:alnum:]])"$suffix".png)

        if [[ ! -f "${old[0]}" || ! -f "${new[0]}" ]]; then
            echo "::warning::$label has no pair of screenshots for $state."
            continue
        fi

        size=$(magick identify -format '%wx%h' "${new[0]}")
        title="$label, $state, screen $size at 1:1 (left Avalonia, right Electron)"
        magick montage -font DejaVu-Sans -pointsize 18 -title "$title" "${old[0]}" "${new[0]}" -tile 2x1 \
            -geometry +8+8 "$2/$(basename "$job")-$state.png"
    done
done

ls "$2"
