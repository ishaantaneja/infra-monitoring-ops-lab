#!/usr/bin/env bash
# Check whether a TCP service on HOST:PORT accepts a connection.
# Prints one tab-separated status line. Exit 0 if the service is up, 1 if down, 2 on usage errors.
set -euo pipefail

usage() {
  cat <<'USAGE'
Usage: check_service.sh [--timeout SECONDS] HOST PORT

  --timeout SECONDS  How long to wait (default: 3)

The status line fields are:
  timestamp  sample_type  host  check  status  rtt_ms  message
USAGE
}

timeout_s=3

while [[ $# -gt 0 ]]; do
  case "$1" in
    --timeout)
      timeout_s="${2:-}"
      shift 2
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    --)
      shift
      break
      ;;
    -*)
      echo "Unknown option: $1" >&2
      usage >&2
      exit 2
      ;;
    *)
      break
      ;;
  esac
done

if [[ $# -ne 2 ]]; then
  usage >&2
  exit 2
fi

host="$1"
port="$2"
timestamp="$(date -Iseconds)"
sample_type="lab-check"

is_number() {
  [[ "$1" =~ ^[0-9]+$ ]]
}

if ! is_number "$timeout_s" || [[ "$timeout_s" -lt 1 ]]; then
  echo "timeout must be a positive integer" >&2
  exit 2
fi

if ! is_number "$port" || [[ "$port" -lt 1 || "$port" -gt 65535 ]]; then
  echo "port must be an integer between 1 and 65535" >&2
  exit 2
fi

emit() {
  local status="$1" rtt_ms="$2" message="$3"
  printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\n' \
    "$timestamp" "$sample_type" "$host" "tcp/${port}" "$status" "$rtt_ms" "$message"
}

start_ns="$(date +%s%N)"
if timeout "$timeout_s" bash -c "echo >/dev/tcp/${host}/${port}" 2>/dev/null; then
  end_ns="$(date +%s%N)"
  rtt="$(awk -v s="$start_ns" -v e="$end_ns" 'BEGIN { printf "%.2f", (e-s)/1000000 }')"
  emit "up" "$rtt" "TCP connect to ${host}:${port} succeeded"
  exit 0
fi

emit "down" "" "TCP connect to ${host}:${port} failed"
exit 1
