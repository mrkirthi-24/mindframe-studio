# Moving the automation to the Mac Mini

Making and posting videos already runs on GitHub, and every key and token is a GitHub repo secret. The Mac does two
jobs only:

1. **3 timers** (`tools/launchd/`) that start GitHub's Make, Post and Compile workflows on time.
2. **4 Claude scheduled tasks**: the writer (06:30 and 15:30), the 8 AM report, the 05:30 strategy study and the
   festival posters (09:00). They run only while the Claude app is open and the Mac is awake.

Both move with `tools/mac_mini_move.sh`. Plan for 30 to 60 minutes. Nothing posts twice as long as you follow the
order: the Mini's timers go on only after the laptop's are off.

## 1. On the laptop: pack

```bash
cd ~/Desktop/mental_health_insta_pipeline && bash tools/mac_mini_move.sh pack
```

This makes `~/Desktop/mindframe-move.tar.gz` (a few hundred KB). It holds the 4 task prompts, Claude's memory notes for
this repo, the files git doesn't carry (8 AM briefs, research notes, uncommitted files), and the script itself.
It holds no keys. AirDrop it to the Mac Mini.

## 2. On the Mac Mini: settings (once)

- **Homebrew**: install from https://brew.sh, then open a new Terminal window.
- **Google Chrome**: install it. The writer uses it to check stills.
- **Claude desktop app**: install it, sign in with the same account, and turn on
  *System Settings → General → Login Items → Claude*.
- **Clock on India time**: *System Settings → General → Date & Time*, time zone **Kolkata (IST)**. Post times and the
  task times follow the Mac's clock.
- **Never sleep, restart after a power cut** (asks for your Mac password):

  ```bash
  sudo pmset -a sleep 0 disksleep 0 autorestart 1 womp 1
  ```

- **Log in by itself after a restart**: *System Settings → Users & Groups → Automatically log in as*. The timers and
  Claude only run while you're logged in. (If FileVault is on, macOS hides this option. Then, after a power cut, someone
  has to type the password once.)

## 3. On the Mac Mini: install

Double-click `mindframe-move.tar.gz` in Downloads, then:

```bash
bash ~/Downloads/mindframe-move/mac_mini_move.sh install
```

It installs git, gh, node and Python 3.11, opens a GitHub login in the browser (log in as **mrkirthi-24**), clones the
repo to `~/Desktop/mental_health_insta_pipeline`, sets up `.venv` and the engine packages, puts back the laptop-only
files, and copies the task prompts and memory into `~/.claude`. If your Mini user name is not `apple`, it fixes the
paths in the task prompts. **It does not switch the timers on.**

## 4. Switch over (same day, back to back)

**a. Laptop: timers off.**

```bash
cd ~/Desktop/mental_health_insta_pipeline && bash tools/mac_mini_move.sh retire
```

Then, in Claude on the laptop, open **Scheduled tasks** and **pause** all 4 tasks.

**b. Mac Mini: timers on.**

```bash
cd ~/Desktop/mental_health_insta_pipeline && bash tools/mac_mini_move.sh timers-on
```

**c. Mac Mini: Claude tasks.** Copying the prompts doesn't register their schedules, so open Claude Code on the Mini in
the repo folder and paste:

> Recreate my 4 scheduled tasks from the SKILL.md files in ~/.claude/scheduled-tasks, with these schedules (Mac clock is IST):
> kahaani-strategy-study 30 5 * * * · kahaani-writer 30 6,15 * * * · kahani-daily-brief 0 8 * * * · festival-posters 0 9 * * *.
> Use the existing SKILL.md text as each prompt, unchanged.

Then reconnect the connectors the tasks use (Gmail and Higgsfield for the festival posters) in the Claude app's settings.

**d. Mac Mini: check.**

```bash
cd ~/Desktop/mental_health_insta_pipeline && bash tools/mac_mini_move.sh check
```

Every line should say `ok`. To test the chain right away, run one Make:

```bash
gh workflow run make-video.yml -f chain=true
```

Then watch it in GitHub → Actions.

## 5. The next morning

- The 8 AM report should arrive from the Mini, and the 06:30 writer run should show a "Writer: N scripts" commit on GitHub.
- On the Mini, `cat /tmp/kahaanipitara-post.log` should be empty or show only gh run messages, not errors.
- Once a day of posts has gone out, the laptop can sleep or go with you. Don't turn its timers or tasks back on while
  the Mini runs; that would double the writer's pushes and the Make runs.

## Notes

- **Festival posters** work in `~/Documents/Festival`, a folder that is not on the laptop either (on 2026-12-10), so
  that task already has nothing to work on. Copy the folder to the Mini if you bring it back.
- **Local video rendering** (the 3.6 GB `models/` folder) is not needed for the automation. Copy it over only if you
  want to render full videos on the Mini (`tools/install_parler.sh`).
- **Going back to the laptop**: run the same steps the other way (`retire` on the Mini, `timers-on` on the laptop).
