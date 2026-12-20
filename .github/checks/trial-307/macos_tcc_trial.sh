# Trial for #307, never landed. Usage: bash .github/checks/trial-307/macos_tcc_trial.sh <copy number>
# Starts the published macOS desktop app as desktop_start.sh does and polls the same System Events window query once a
# second for 60 seconds, recording every reply with its times. When no reply names the window and one was the -25211
# refusal, the copy counts as refused and the candidates run in this order, each with a 60-second limit:
#   wait     the same osascript query, retried alone
#   scoped   the System Events query asked about the app's own process only
#   ax       the window read through the Python macOS driver's own accessibility calls, no System Events
#   segrant  Accessibility granted to com.apple.systemevents in the system TCC database, as claudiopi/thermi PR 345
#   tccd     the osascript Accessibility row re-inserted and tccd restarted with backoff, as MichielDean/RipCut PR 51
#   killasa  AuthenticationServicesAgent ended, so that launchd starts it again when asked
# Odd copies run segrant before tccd and even copies tccd before segrant. Each candidate after the first starts with one
# probe, and a candidate is not measured when that probe already finds the window. segrant's row is removed again
# after its measurement. Between wait and scoped, one System Events pass over every process names each process whose
# window query fails. Always exits 0; the outcome is in $RUNNER_TEMP/trial and in the lines starting TRIAL.
set -uo pipefail
copy="$1"
title="Palworld Randomizer"
limit=60
executable=".publish/macOS/PalworldRandomizer.Desktop"
out="$RUNNER_TEMP/trial"
replies="$out/replies.tsv"
results="$out/results.txt"
system_db="/Library/Application Support/com.apple.TCC/TCC.db"
here="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$out"

stamp() { perl -MPOSIX=strftime -MTime::HiRes=time -e '$t = time; print strftime("%H:%M:%S", gmtime $t),
    sprintf(".%03d", ($t - int $t) * 1000)'; }

record() { echo "TRIAL $(stamp) $*" | tee -a "$results"; }

every_process='tell application "System Events" to get name of every window of every process'

# One System Events window query, by default the one desktop_start.sh asks. Sets reply_kind to found, refused or other.
probe() {
    local phase="$1" query="${2:-$every_process}" started ended reply code flat
    started=$(stamp)
    reply=$(osascript -e "$query" 2>&1)
    code=$?
    ended=$(stamp)
    flat=$(tr '\n\t' '  ' <<< "$reply" | cut -c1-400)

    if grep -Fq "$title" <<< "$reply"; then
        reply_kind=found
    elif grep -Fq -- "-25211" <<< "$reply"; then
        reply_kind=refused
    else
        reply_kind=other
    fi

    printf '%s\t%s\t%s\t%s\t%s\t%s\n' "$phase" "$started" "$ended" "$code" "$reply_kind" "$flat" >> "$replies"
    echo "reply $phase $started-$ended exit=$code $reply_kind: $(cut -c1-160 <<< "$flat")"
}

# Polls the query once a second until it finds the window or the seconds pass. Returns 0 once found.
poll() {
    local phase="$1" seconds="$2" query="${3:-$every_process}" begin=$SECONDS refused=0
    while ((SECONDS - begin < seconds)); do
        sleep 1
        probe "$phase" "$query"
        [[ $reply_kind == refused ]] && refused=$((refused + 1))

        if [[ $reply_kind == found ]]; then
            record "$phase found after $((SECONDS - begin)) s, $refused refused replies before"
            return 0
        fi
    done
    record "$phase not found within $seconds s, $refused refused replies"
    return 1
}

# Probes once before a candidate. Returns 1 and records the candidate as not measured when the window is found.
still_refused() {
    probe "$1-pre"

    if [[ $reply_kind == found ]]; then
        record "$1 NOT-MEASURED: the probe before it found the window"
        return 1
    fi
    record "$1 precondition: $reply_kind"
}

candidate_wait() {
    if poll wait "$limit"; then record "wait SUCCEEDED"; else record "wait FAILED"; fi
}

# Names each process whose window query through System Events fails, with its error.
scan() {
    record "scan of every process: $(osascript "$here/refusing_processes.applescript" 2>&1 | tr '\n' ';')"
    record "AuthenticationServicesAgent processes: $(pgrep -lx AuthenticationServicesAgent | tr '\n' ' ')"
}

candidate_scoped() {
    still_refused scoped || return 0
    local query="tell application \"System Events\" to get name of every window of (first process whose unix id is $host)"
    if poll scoped "$limit" "$query"; then record "scoped SUCCEEDED"; else record "scoped FAILED"; fi
}

candidate_killasa() {
    still_refused killasa || return 0
    record "killasa ending: $(pgrep -lx AuthenticationServicesAgent | tr '\n' ' ')"
    killall AuthenticationServicesAgent || true
    if poll killasa "$limit"; then record "killasa SUCCEEDED"; else record "killasa FAILED"; fi
    record "AuthenticationServicesAgent processes after: $(pgrep -lx AuthenticationServicesAgent | tr '\n' ' ')"
}

candidate_ax() {
    still_refused ax-osascript
    if python3 -B "$here/ax_window.py" "$host" "$limit" | tee -a "$out/ax.txt"; then
        record "ax SUCCEEDED"
    else
        record "ax FAILED"
    fi
}

candidate_segrant() {
    still_refused segrant || return 0
    local where="service='kTCCServiceAccessibility' AND client='com.apple.systemevents'"
    local start answers id
    sudo sqlite3 "$system_db" ".mode insert access" "SELECT * FROM access WHERE $where" > "$out/segrant-before.sql"
    record "segrant rows before: $(wc -l < "$out/segrant-before.sql")"
    sudo sqlite3 "$system_db" "INSERT OR REPLACE INTO access
        (service, client, client_type, auth_value, auth_reason, auth_version, flags, last_modified)
        VALUES ('kTCCServiceAccessibility', 'com.apple.systemevents', 0, 2, 4, 1, 0,
        CAST(strftime('%s', 'now') AS INTEGER))"
    sudo sqlite3 "$system_db" "SELECT service, client, auth_value FROM access WHERE $where"
    probe segrant-row-only
    record "segrant row inserted; probe before restarting System Events: $reply_kind"
    killall "System Events" || true
    start=$(date '+%Y-%m-%d %H:%M:%S')
    local system_events="/System/Library/CoreServices/System Events.app/Contents/MacOS/System Events"
    launchctl submit -l trial.system-events -- "$system_events"
    answers=""

    for _ in $(seq 30); do
        sleep 1
        sudo log show --start "$start" --style compact --predicate 'process == "tccd"' > "$out/segrant-tccd.log"
        answers=$(for id in $(grep 'subject=com.apple.systemevents,' "$out/segrant-tccd.log" | grep -o 'msgID=[0-9.]*' |
            sort -u); do
            grep -q "AUTHREQ_CTX: $id, .*service=kTCCService\(Accessibility\|ListenEvent\)," "$out/segrant-tccd.log" ||
                continue
            grep "AUTHREQ_RESULT: $id," "$out/segrant-tccd.log" | grep -o 'authValue=[0-9]' || true
        done)
        [[ -n $answers ]] && break
    done
    launchctl remove trial.system-events

    for _ in $(seq 30); do
        pgrep -x "System Events" > /dev/null || break
        sleep 1
    done
    record "segrant TCC's answers for System Events alone: $(tr '\n' ' ' <<< "${answers:-none}")"
    if poll segrant "$limit"; then record "segrant SUCCEEDED"; else record "segrant FAILED"; fi
    sudo sqlite3 "$system_db" "DELETE FROM access WHERE $where"
    sudo sqlite3 "$system_db" < "$out/segrant-before.sql"
    record "segrant rows restored to the $(wc -l < "$out/segrant-before.sql") from before"
}

candidate_tccd() {
    still_refused tccd || return 0
    local begin=$SECONDS pause=5 attempt=0
    while ((SECONDS - begin < limit)); do
        attempt=$((attempt + 1))
        sudo sqlite3 "$system_db" < "$out/osascript-row.sql"
        sudo killall tccd 2> /dev/null || true
        record "tccd attempt $attempt: osascript row re-inserted, tccd restarted"

        if poll "tccd-$attempt" "$pause"; then
            record "tccd SUCCEEDED after $((SECONDS - begin)) s"
            return 0
        fi
        pause=$((pause + 5))
    done
    record "tccd FAILED"
}

sudo sqlite3 "$system_db" ".mode insert access" "SELECT * FROM access WHERE service='kTCCServiceAccessibility'
    AND client='/usr/bin/osascript'" | sed 's/^INSERT INTO/INSERT OR REPLACE INTO/' > "$out/osascript-row.sql"
record "osascript Accessibility rows in the system database: $(wc -l < "$out/osascript-row.sql")"
cat "$out/osascript-row.sql"
: > "$replies"
"$executable" > "$out/host-output.txt" 2>&1 &
host=$!
trap 'kill "$host" 2> /dev/null || true' EXIT
record "copy $copy host pid $host started"
begin=$SECONDS
found=""
refused=0

while ((SECONDS - begin < limit)); do
    sleep 1
    probe baseline
    [[ $reply_kind == refused ]] && refused=$((refused + 1))

    if [[ $reply_kind == found ]]; then
        found="yes"
        break
    fi

    if ! kill -0 "$host" 2> /dev/null; then
        record "baseline HOST-EXITED after $((SECONDS - begin)) s"
        exit 0
    fi
done

if [[ -n $found ]]; then
    record "baseline NOT-REFUSED: found after $((SECONDS - begin)) s, $refused refused replies before"
    sleep 5
    exit 0
fi

if ((refused == 0)); then
    record "baseline OTHER: not found within $limit s and no refused reply"
    exit 0
fi
record "baseline REFUSED: not found within $limit s, $refused refused replies"
candidate_wait
scan
candidate_scoped
candidate_ax

if ((copy % 2)); then
    candidate_segrant
    candidate_tccd
else
    candidate_tccd
    candidate_segrant
fi
candidate_killasa
record "done"
exit 0
