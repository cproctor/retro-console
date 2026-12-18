#!/bin/bash
# Launcher for the retro console, run inside xterm by retro-console.service.
#
# - Press Shift+S within TIMEOUT seconds to stay on the desktop.
# - Rollback safety: the console git-pulls itself on startup.  If a pulled
#   commit makes the console crash within STABLE_SECS, we return to the last
#   commit that ran stably (.git/retro-last-good) and record the bad commit in
#   `git config retro.badcommit` so the pull step won't re-fetch it until
#   upstream moves on.  Uncommitted local changes are never discarded
#   (git reset --keep refuses instead).
TIMEOUT=${TIMEOUT:-5}
STABLE_SECS=${STABLE_SECS:-60}

cd "$(dirname "$0")/.." || exit 1
GOOD_FILE="$(git rev-parse --git-dir)/retro-last-good"

echo ""
echo "  Retro Console"
echo ""
echo "  Press Shift+S within $TIMEOUT seconds to stay on desktop."
echo ""

if IFS= read -r -s -n 1 -t "$TIMEOUT" key && [ "$key" = "S" ]; then
    echo "  Console skipped. Desktop is ready."
    echo "  Run:  systemctl --user start retro-console"
    systemctl --user stop retro-console &
    sleep infinity
fi

started=$SECONDS
"$HOME/.local/bin/uv" run retro-console &
pid=$!

# If the console is still up after STABLE_SECS, remember this commit as good.
( sleep "$STABLE_SECS"; kill -0 "$pid" 2>/dev/null && git rev-parse HEAD > "$GOOD_FILE" ) &
marker=$!

wait "$pid"
rc=$?
kill "$marker" 2>/dev/null

if [ "$rc" -ne 0 ] && [ $((SECONDS - started)) -lt "$STABLE_SECS" ] && [ -s "$GOOD_FILE" ]; then
    good="$(cat "$GOOD_FILE")"
    head="$(git rev-parse HEAD)"
    if [ "$good" != "$head" ] && git merge-base --is-ancestor "$good" "$head"; then
        echo "  Console crashed on startup at ${head:0:8}; rolling back to ${good:0:8}"
        if git reset --keep "$good"; then
            git config retro.badcommit "$head"
        fi
    fi
fi
exit "$rc"
