set -euo pipefail
echo "${COLOUR_SCHEME:-unset}"
export COLOUR_SCHEME=light
export COLOUR_DEPTH="${COLOUR_DEPTH:-24}"
colour_total=0
printf -v colour_label "%s" "$colour_total"
while read -r colour_name; do
    echo "$colour_name $colour_label"
done < /dev/null
echo The neighbour count is "$COLOUR_DEPTH"
