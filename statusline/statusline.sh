#!/usr/bin/env bash
# Claude Code status line: CPU, RAM and disk. Claude Code pipes session JSON on stdin; this ignores it.
cat >/dev/null
read -r _ a b c d e f g _ < /proc/stat; t1=$((a+b+c+d+e+f+g)); i1=$((d+e))
sleep 0.2
read -r _ a b c d e f g _ < /proc/stat; t2=$((a+b+c+d+e+f+g)); i2=$((d+e))
cpu=$(( (100 * ((t2-t1) - (i2-i1))) / ((t2-t1) > 0 ? (t2-t1) : 1) ))
ram=$(awk '/MemTotal/{t=$2} /MemAvailable/{a=$2} END{printf "%.1f/%.1fG", (t-a)/1048576, t/1048576}' /proc/meminfo)
disk=$(df -h / | awk 'NR==2{print $4}')
printf 'cpu %d%% · ram %s · disk %s free' "$cpu" "$ram" "$disk"
