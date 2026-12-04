# Maintaining esp32-iot-kit

The goal is **20+ contributors**. People come back to projects that answer fast, keep easy work available and ship
often. This is the routine that does that, in about 2 hours a week.

## Every day (5 minutes)

- Open https://github.com/notifications and reply to anything new in esp32-iot-kit. Target: **first human reply in under
  48 hours**. A short "thanks, looking at it this weekend" counts. Saved replies: [TRIAGE.md](TRIAGE.md).
- Fork PRs need a click to run CI (**Actions → Approve and run**). Review the diff first: workflows from forks run
  with read-only tokens, but don't approve anything that touches `.github/` without reading it.

## Every week (Monday, ~1.5 h)

1. **Report.** Run `scripts/weekly_report.sh` and paste the table into the "Weekly report" Discussion (or your notes).
   It shows stars, forks, contributors, open/closed external PRs, issues nobody has answered, and traffic.
2. **Zero unanswered.** Every issue or PR from someone else has a reply. Stale claims (14 days of silence) get the
   "stale claim" reply.
3. **Three new good first issues.** Each one has: context, files to touch, acceptance criteria and a hint (copy the
   format of an existing one). Labels: `good first issue` + `difficulty/easy` + an `area/*`. Keep at least 15 open.
   Good sources: TODO/`ponytail:` comments, things you postponed, docs and translations, field data.
4. **Review PRs.** Merge locally with `git merge --no-ff` once CI is green. Thank the author in the PR, and add them
   to the README's contributors table (`npx @all-contributors/cli add <user> <type>`, or comment
   `@all-contributors please add @user for code` if the bot app is installed).

## Every two weeks: release

Even a small release gives new contributors something to point at.

1. Update `CHANGELOG.md`: move "Unreleased" under the new version and **name every contributor** of the release
   (`@user`).
2. Bump the version, tag `vX.Y.Z`, push the tag. Publish a GitHub Release for the tag; attach the `esp32dev` firmware `.bin` from `pio run` so people can flash without building. (This is a template app, not a library, so it is not published to the PlatformIO registry.)
3. Check the GitHub release: the notes are generated from merged PRs (`.github/release.yml`) and GitHub adds a
   "New Contributors" section on its own. Add a one-line thank-you at the top.
4. Post a short "what's new + thanks @…" in Discussions → Announcements.

## Every month

- Re-read [ROADMAP.md](../ROADMAP.md); close or relabel issues that no longer fit.
- Look at the traffic referrers in the weekly report: they show which channels actually bring people. Do more of
  what works.
- Invite repeat contributors (2+ merged PRs) to triage: GitHub lets you give the Triage role without write access.

## Numbers to watch

| Metric | Where | Healthy |
|---|---|---|
| Time to first reply | weekly report, "unanswered" | 0 issues waiting > 48 h |
| Open good first issues | label page | ≥ 15 |
| External PRs merged / month | weekly report | growing |
| Contributors | README table, `gh api repos/Joaquincuevas/esp32-iot-kit/contributors` | +2 per month gets to 20 in a year |
