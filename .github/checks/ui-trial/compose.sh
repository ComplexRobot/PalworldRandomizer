# Usage: bash .github/checks/ui-trial/compose.sh <Python> <output folder> <target>...
# Prepares an input method for Pinyin, as far as the system lets it, and runs compose.py for each target with the React
# page and the plain page. Fails when one of them failed.
set -euo pipefail
python=$1
output=$2
shift 2
status=0

if [[ "$RUNNER_OS" == Linux ]]; then
    export GTK_IM_MODULE=ibus XMODIFIERS=@im=ibus QT_IM_MODULE=ibus
    ibus-daemon --daemonize --replace --xim --panel disable
    sleep 3
    ibus list-engine | grep -i -A3 chinese || true
elif [[ "$RUNNER_OS" == Windows ]]; then
    timeout 900 powershell -NoProfile -Command 'try { Install-Language zh-CN } catch { Write-Output "$_" }
        $list = Get-WinUserLanguageList; $list.Add("zh-CN"); Set-WinUserLanguageList $list -Force
        Get-WinUserLanguageList | Format-List LanguageTag, InputMethodTips' || true
fi

for target in "$@"; do
    for version in react-flex plain; do
        echo "== $target with $version"
        "$python" -B .github/checks/ui-trial/compose.py "$target" "$version" pages "$output" || status=1
    done
done

exit "$status"
