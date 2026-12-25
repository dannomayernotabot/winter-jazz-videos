#!/bin/bash
# Uploads what this machine has finished of its part: push_part.sh i n BRANCH [make_film options]
# Can be given at any time, also while the part is running; only new files travel. A new machine fetches the folder and goes on with 'film_part.py take'.
set -e
i=$1; n=$2; b=$3; shift 3; cd "$(dirname "$0")/.."; R=$PWD; W=$R/build/upload
git fetch -q origin "+refs/heads/$b:refs/remotes/origin/$b" 2>/dev/null || true
if [ ! -e "$W/.git" ]; then git worktree prune; git rev-parse -q --verify "origin/$b" >/dev/null && git worktree add -q --detach --no-checkout "$W" "origin/$b" || git worktree add -q --detach --no-checkout "$W" HEAD; git -C "$W" sparse-checkout set --no-cone "/final/"; git -C "$W" checkout -q; fi
python3 scripts/film_part.py pack "$i/$n" --out "$W/final/part$i" --so-far "$@" | tail -2
cd "$W"; git add -f -A --sparse final; v=$(git ls-files "final/part$i" | grep -c '\.mp4$' || true); d=$(ls "final/part$i/clips" 2>/dev/null | grep -c '\.mp4$' || true)
[ "$v" = "$d" ] || { echo "ERROR: git holds $v pieces of video of $d"; exit 1; }
git diff --cached --quiet || git commit -q -m "Film part $i of $n: $v pieces of video" -m "${ATTRIBUTION:-}"
for k in 1 2 3 4 5; do git push -q origin "HEAD:refs/heads/$b" && break; [ $k = 5 ] && { echo "ERROR: push failed"; exit 1; }; sleep $((k * 5)); git fetch -q origin "$b" && git merge -q --no-edit FETCH_HEAD || true; done
[ "$(git ls-remote origin "refs/heads/$b" | cut -f1)" = "$(git rev-parse HEAD)" ] && echo "uploaded: part $i, $v pieces of video, $(du -sh "final/part$i" | cut -f1)"
