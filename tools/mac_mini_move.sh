#!/bin/bash
# Move the कहानी पिटारा automation from one Mac to another (laptop -> Mac Mini).
# Step by step guide: MOVE_TO_MAC_MINI.md. Commands, in order:
#
#   on the OLD Mac:  bash tools/mac_mini_move.sh pack       -> ~/Desktop/mindframe-move.tar.gz (AirDrop it)
#   on the NEW Mac:  bash mindframe-move/mac_mini_move.sh install
#   on the OLD Mac:  bash tools/mac_mini_move.sh retire     (timers off here; pause Claude tasks in the app)
#   on the NEW Mac:  bash tools/mac_mini_move.sh timers-on
#   on the NEW Mac:  bash tools/mac_mini_move.sh check
#
# No secrets travel: they live in GitHub repo secrets. The pack holds the Claude task prompts, Claude's memory notes
# for this repo and the few files that exist only on this Mac (gitignored briefs and research notes).
set -euo pipefail

REPO_SLUG="mrkirthi-24/mindframe-studio"
REPO_NAME="mindframe-studio"
TASKS="festival-posters kahaani-writer kahani-daily-brief kahaani-strategy-study"
TIMERS="com.kahaanipitara.make com.kahaanipitara.post com.kahaanipitara.compile"
# Files that git does not carry but the tasks read or write.
LOCAL_ONLY="channels/kids_stories/briefs channels/mental_health/RESEARCH.md"

say()  { printf '\033[1m==> %s\033[0m\n' "$*"; }
warn() { printf '\033[33m!!  %s\033[0m\n' "$*"; }
die()  { printf '\033[31mxx  %s\033[0m\n' "$*" >&2; exit 1; }

# Claude stores per-project memory under ~/.claude/projects/<path with every non-alphanumeric char turned into ->.
memory_dir() { echo "$HOME/.claude/projects/$(printf '%s' "$1" | sed 's/[^a-zA-Z0-9]/-/g')/memory"; }

repo_root() {
  local here
  here="$(cd "$(dirname "$0")/.." && pwd)"
  if [ -f "$here/config.yaml" ] && [ -d "$here/.git" ]; then echo "$here"; else echo "$HOME/Desktop/$REPO_NAME"; fi
}

cmd_pack() {
  local repo out stage
  repo="$(repo_root)"
  [ -d "$repo/.git" ] || die "repo not found at $repo"
  out="$HOME/Desktop/mindframe-move.tar.gz"
  stage="$(mktemp -d)/mindframe-move"
  mkdir -p "$stage/scheduled-tasks" "$stage/memory" "$stage/local-files"

  say "Claude scheduled task prompts"
  for t in $TASKS; do
    if [ -f "$HOME/.claude/scheduled-tasks/$t/SKILL.md" ]; then
      cp -R "$HOME/.claude/scheduled-tasks/$t" "$stage/scheduled-tasks/"; echo "   $t"
    else warn "task $t not found, skipped"; fi
  done

  say "Claude memory for this repo"
  local mem; mem="$(memory_dir "$repo")"
  if [ -d "$mem" ]; then cp -R "$mem/." "$stage/memory/"; ls "$stage/memory" | sed 's/^/   /'
  else warn "no memory folder at $mem"; fi

  say "Files only on this Mac (gitignored or not committed yet)"
  local f
  { for f in $LOCAL_ONLY; do echo "$f"; done; git -C "$repo" ls-files --others --exclude-standard; } | sort -u |
  while IFS= read -r f; do
    [ -n "$f" ] && [ -e "$repo/$f" ] || continue
    mkdir -p "$stage/local-files/$(dirname "$f")"
    cp -R "$repo/$f" "$stage/local-files/$f"; echo "   $f"
  done

  cp "$0" "$stage/mac_mini_move.sh"
  [ -f "$repo/MOVE_TO_MAC_MINI.md" ] && cp "$repo/MOVE_TO_MAC_MINI.md" "$stage/"
  printf 'FROM_HOME=%s\nFROM_REPO=%s\nPACKED=%s\n' "$HOME" "$repo" "$(date '+%Y-%m-%d %H:%M %Z')" > "$stage/FROM.txt"

  tar -czf "$out" -C "$(dirname "$stage")" mindframe-move
  rm -rf "$(dirname "$stage")"
  say "Done: $out ($(du -h "$out" | cut -f1)). AirDrop it to the Mac Mini, double-click it there, then run:"
  echo "   bash ~/Downloads/mindframe-move/mac_mini_move.sh install"
}

need_brew_pkg() {  # need_brew_pkg <command> <formula>
  if ! command -v "$1" >/dev/null 2>&1; then say "Installing $2"; brew install "$2"; fi
}

cmd_install() {
  local pack repo from_home from_repo
  pack="$(cd "$(dirname "$0")" && pwd)"
  [ -f "$pack/FROM.txt" ] || die "run this from the unpacked mindframe-move folder (FROM.txt missing)"
  from_home="$(sed -n 's/^FROM_HOME=//p' "$pack/FROM.txt")"
  from_repo="$(sed -n 's/^FROM_REPO=//p' "$pack/FROM.txt")"
  repo="$HOME/Desktop/$REPO_NAME"

  say "1/7 Tools (Homebrew, git, gh, node, Python 3.11)"
  if ! command -v brew >/dev/null 2>&1; then
    [ -x /opt/homebrew/bin/brew ] && eval "$(/opt/homebrew/bin/brew shellenv)" ||
      die "Homebrew missing. Install it from https://brew.sh, open a new Terminal, run this again."
  fi
  need_brew_pkg git git
  need_brew_pkg gh gh
  need_brew_pkg node node
  need_brew_pkg python3.11 python@3.11
  [ -d "/Applications/Google Chrome.app" ] ||
    warn "Google Chrome not installed. The writer task needs it for stills: install from google.com/chrome."

  say "2/7 GitHub login"
  if ! gh auth status >/dev/null 2>&1; then
    echo "   A browser login opens. Pick GitHub.com, HTTPS, and log in as the account that owns $REPO_SLUG."
    gh auth login --hostname github.com --git-protocol https --web
  fi
  gh auth setup-git

  say "3/7 Repo at $repo"
  if [ -d "$repo/.git" ]; then git -C "$repo" pull --rebase -q
  else mkdir -p "$(dirname "$repo")"; gh repo clone "$REPO_SLUG" "$repo"; fi
  # Until this script and its guide are committed, the clone lacks them; the later steps run them from the repo.
  [ -f "$repo/tools/mac_mini_move.sh" ] || cp "$pack/mac_mini_move.sh" "$repo/tools/"
  [ -f "$repo/MOVE_TO_MAC_MINI.md" ] || { [ -f "$pack/MOVE_TO_MAC_MINI.md" ] && cp "$pack/MOVE_TO_MAC_MINI.md" "$repo/"; }
  git -C "$repo" config user.name >/dev/null || git -C "$repo" config user.name "$(gh api user -q .login)"
  git -C "$repo" config user.email >/dev/null ||
    git -C "$repo" config user.email "$(gh api user -q '.id').$(gh api user -q .login)@users.noreply.github.com"

  say "4/7 Python venv + engine packages"
  [ -x "$repo/.venv/bin/python" ] || python3.11 -m venv "$repo/.venv"
  "$repo/.venv/bin/pip" install -q --upgrade pip
  "$repo/.venv/bin/pip" install -q -r "$repo/requirements.txt"
  (cd "$repo/engine" && npm ci --no-audit --no-fund)

  say "5/7 Files that were only on the old Mac"
  if [ -d "$pack/local-files" ] && [ -n "$(ls -A "$pack/local-files")" ]; then
    cp -R "$pack/local-files/." "$repo/"; (cd "$pack/local-files" && find . -type f | sed 's#^\./#   #')
  fi

  # Task prompts and memory name the old Mac's repo and home folders; point them at this one.
  fix_paths() {
    find "$1" -type f -name '*.md' -exec sed -i '' -e "s#$from_repo#$repo#g" -e "s#$from_home/#$HOME/#g" {} +
  }

  say "6/7 Claude task prompts -> ~/.claude/scheduled-tasks"
  mkdir -p "$HOME/.claude/scheduled-tasks"
  local t
  for t in "$pack"/scheduled-tasks/*/; do
    t="$(basename "$t")"
    if [ -e "$HOME/.claude/scheduled-tasks/$t" ]; then warn "$t already here, left as is"; continue; fi
    cp -R "$pack/scheduled-tasks/$t" "$HOME/.claude/scheduled-tasks/"; echo "   $t"
  done
  fix_paths "$HOME/.claude/scheduled-tasks"

  say "7/7 Claude memory for this repo"
  local mem; mem="$(memory_dir "$repo")"
  mkdir -p "$mem"
  cp -Rn "$pack/memory/." "$mem/" 2>/dev/null || true
  fix_paths "$mem"
  echo "   $mem"

  echo
  say "Installed. Timers are NOT on yet, so nothing runs twice. Next (MOVE_TO_MAC_MINI.md):"
  echo "   1. Old Mac:  bash tools/mac_mini_move.sh retire   and pause its 4 Claude tasks"
  echo "   2. Here:     bash $repo/tools/mac_mini_move.sh timers-on"
  echo "   3. Here:     ask Claude to recreate the 4 scheduled tasks (prompt in the guide)"
  echo "   4. Here:     bash $repo/tools/mac_mini_move.sh check"
}

cmd_retire() {
  local l
  for l in $TIMERS; do
    if [ -f "$HOME/Library/LaunchAgents/$l.plist" ]; then
      launchctl unload "$HOME/Library/LaunchAgents/$l.plist" 2>/dev/null || true
      rm "$HOME/Library/LaunchAgents/$l.plist"; echo "   off: $l"
    fi
  done
  say "Timers off on this Mac (copies stay in tools/launchd/)."
  warn "Now open Claude here -> Scheduled tasks and pause: ${TASKS// /, }."
}

cmd_timers_on() {
  local repo gh_bin l
  repo="$(repo_root)"
  gh_bin="$(command -v gh || true)"
  [ -n "$gh_bin" ] || die "gh not found; run install first"
  gh auth status >/dev/null 2>&1 || die "gh is not logged in; run: gh auth login"
  [ "$(date +%Z)" = "IST" ] ||
    warn "Clock is $(date +%Z), not IST. Post times assume India time: System Settings -> General -> Date & Time."
  mkdir -p "$HOME/Library/LaunchAgents"
  for l in $TIMERS; do
    sed "s#/opt/homebrew/bin/gh#$gh_bin#g" "$repo/tools/launchd/$l.plist" > "$HOME/Library/LaunchAgents/$l.plist"
    launchctl unload "$HOME/Library/LaunchAgents/$l.plist" 2>/dev/null || true
    launchctl load "$HOME/Library/LaunchAgents/$l.plist"; echo "   on: $l"
  done
  say "Timers on. Logs: /tmp/kahaanipitara-*.log"
}

cmd_check() {
  local repo ok=1 l t
  repo="$(repo_root)"
  # pipefail off inside checks: `cmd | grep -q` would otherwise fail when grep exits early and cmd gets SIGPIPE.
  chk() { if (set +o pipefail; eval "$2") >/dev/null 2>&1; then echo "   ok   $1"; else echo "   FIX  $1"; ok=0; fi; }
  say "Checks"
  chk "gh logged in"                    "gh auth status"
  chk "repo can pull"                   "git -C '$repo' fetch -q"
  chk "Python venv works"               "'$repo/.venv/bin/python' -c 'import yaml, PIL, edge_tts'"
  chk "engine packages installed"       "test -d '$repo/engine/node_modules'"
  chk "Google Chrome installed"         "test -d '/Applications/Google Chrome.app'"
  chk "clock on India time (IST)"       "test \"\$(date +%Z)\" = IST"
  for l in $TIMERS; do chk "timer $l loaded" "launchctl list | grep -q '$l'"; done
  for t in $TASKS; do chk "task prompt $t" "test -f '$HOME/.claude/scheduled-tasks/$t/SKILL.md'"; done
  chk "Mac never sleeps (pmset sleep 0)" "pmset -g | grep -Eq '^ *sleep +0'"
  chk "restart after power cut"          "pmset -g | grep -Eq 'autorestart +1'"
  chk "Claude opens at login"            "osascript -e 'tell application \"System Events\" to get the name of every login item' | grep -qi claude"
  echo
  if [ "$ok" = 1 ]; then say "All good."; else warn "Fix the FIX lines (MOVE_TO_MAC_MINI.md says how)."; fi
  echo "   Claude's scheduled tasks themselves: open Claude -> Scheduled tasks, all 4 should be on with a next run time."
}

case "${1:-}" in
  pack) cmd_pack ;;
  install) cmd_install ;;
  retire) cmd_retire ;;
  timers-on) cmd_timers_on ;;
  check) cmd_check ;;
  *) sed -n '2,10p' "$0" | sed 's/^# \{0,1\}//'; exit 1 ;;
esac
