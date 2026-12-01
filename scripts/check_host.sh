#!/usr/bin/env bash
# Check whether a lab host answers ICMP ping, or a TCP port if --port is set.
# Prints one tab-separated status line. Exit 0 if the host is up, 1 if down, 2 on usage errors.
set -euo pipefail

usage() {
  cat <<'USAGE'
Usage: check_host.sh [--timeout SECONDS] [--port PORT] HOST

  --timeout SECONDS  How long to wait (default: 3)
  --port PORT        Use a TCP connect check on PORT instead of ICMP

The status line fields are:
  timestamp  sample_type  host  check  status  rtt_ms  message
USAGE
}

timeout_s=3
port=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    --timeout)
      timeout_s="${2:-}"
      shift 2
      ;;
    --port)
      port="${2:-}"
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

if [[ $# -ne 1 || -z "${1:-}" ]]; then
  usage >&2
  exit 2
fi

host="$1"
timestamp="$(date -Iseconds)"
sample_type="lab-check"

is_number() {
  [[ "$1" =~ ^[0-9]+$ ]]
}

if ! is_number "$timeout_s" || [[ "$timeout_s" -lt 1 ]]; then
  echo "timeout must be a positive integer" >&2
  exit 2
fi

if [[ -n "$port" ]]; then
  if ! is_number "$port" || [[ "$port" -lt 1 || "$port" -gt 65535 ]]; then
    echo "port must be an integer between 1 and 65535" >&2
    exit 2
  fi
fi

emit() {
  local check="$1" status="$2" rtt_ms="$3" message="$4"
  printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\n' \
    "$timestamp" "$sample_type" "$host" "$check" "$status" "$rtt_ms" "$message"
}

tcp_check() {
  local start_ns end_ns rtt
  start_ns="$(date +%s%N)"
  if timeout "$timeout_s" bash -c "echo >/dev/tcp/${host}/${port}" 2>/dev/null; then
    end_ns="$(date +%s%N)"
    rtt="$(awk -v s="$start_ns" -v e="$end_ns" 'BEGIN { printf "%.2f", (e-s)/1000000 }')"
    emit "tcp/${port}" "up" "$rtt" "TCP connect to ${host}:${port} succeeded"
    return 0
  fi
  emit "tcp/${port}" "down" "" "TCP connect to ${host}:${port} failed"
  return 1
}

icmp_check() {
  if ! command -v ping >/dev/null 2>&1; then
    emit "icmp" "down" "" "ping is not available on this system"
    return 1
  fi

  local output rc rtt
  set +e
  output="$(ping -c 1 -W "$timeout_s" "$host" 2>&1)"
  rc=$?
  set -e

  if [[ $rc -eq 0 ]]; then
    rtt="$(printf '%s\n' "$output" | awk -F'=' '/time=/{print $NF; exit}' | awk '{print $1}')"
    emit "icmp" "up" "${rtt:-}" "ICMP echo from ${host} succeeded"
    return 0
  fi
  emit "icmp" "down" "" "ICMP echo from ${host} failed"
  return 1
}

if [[ -n "$port" ]]; then
  tcp_check
else
  icmp_check
fi
