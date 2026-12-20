# Trial for #307, never landed. Records the job's start time for tcc_log.sh, and the machine, the TCC grants and the
# TCC and System Events processes as the job starts.
set -uo pipefail
out="$RUNNER_TEMP/trial"
mkdir -p "$out"
echo "TRIAL_START=$(date '+%Y-%m-%d %H:%M:%S')" >> "$GITHUB_ENV"
{
    echo "runner $RUNNER_NAME image $ImageOS $ImageVersion"
    sw_vers
    echo "boot: $(sysctl -n kern.boottime)"
    echo "now: $(date -u)"
    uptime
    for db in "/Library/Application Support/com.apple.TCC/TCC.db" \
        "$HOME/Library/Application Support/com.apple.TCC/TCC.db"; do
        echo "== $db"
        sudo sqlite3 "$db" "SELECT service, client, client_type, auth_value, auth_reason, auth_version,
            csreq IS NOT NULL, policy_id, indirect_object_identifier, flags, last_modified FROM access
            WHERE service IN ('kTCCServiceAccessibility', 'kTCCServiceAppleEvents', 'kTCCServicePostEvent',
            'kTCCServiceListenEvent') ORDER BY service, client"
    done
    echo "== processes"
    ps -axo pid,ppid,user,lstart,command | grep -E 'tccd|System Events|hosted-compute|Runner\.|AuthenticationServicesAgent' | grep -v grep
} 2>&1 | tee "$out/start.txt"
