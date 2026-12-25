#!/bin/bash
# small.sh cmd... : runs a small Blender job (under 2.5 GB, under 5 minutes) beside the one big job that holds /tmp/blender-render.lock.
# One small job at a time. It starts when 4 GB are free, runs at low priority, and stops itself, never anything else, when memory gets short.
exec 8>/tmp/blender-small.lock; flock 8
C=/sys/fs/cgroup/memory$(awk -F: '$2=="memory"{print $3}' /proc/self/cgroup); [ -r $C/memory.limit_in_bytes ] || C=/sys/fs/cgroup/memory
free_() { awk -v lim=$(cat $C/memory.limit_in_bytes 2>/dev/null || echo 0) '/^MemAvailable/{a=$2/1024} /^total_(rss|shmem) /{u+=$2/1048576} END{b=lim/1048576-u; if (lim>0 && b<a) a=b; print int(a)}' /proc/meminfo $C/memory.stat 2>/dev/null; }
until [ $(free_) -gt 4000 ]; do sleep 2; done
"${NICE:-nice}" -n 15 "$@" 8>&- & p=$!; t=$SECONDS
while kill -0 $p 2>/dev/null; do
  r=$(ps -o rss= -p $p | awk '{print int($1/1024)}'); f=$(free_); why=
  [ ${r:-0} -gt ${MAXMB:-2500} ] && why="it uses $r MB"; [ $f -lt 1200 ] && why="only $f MB are free"; [ $((SECONDS - t)) -gt ${LIMIT:-300} ] && why="it ran for ${LIMIT:-300} s"
  [ -n "$why" ] && kill -9 $p && echo "small.sh: stopped this job because $why" >&2; sleep .5
done; wait $p
