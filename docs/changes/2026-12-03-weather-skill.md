# Change Proposal: Get a place's weather from the national service, in one skill every task uses

## Summary

Luminary gets a fifth skill, `weather`: given a place and a time, it returns the forecast of the national weather service for that place, with the issue time and the area the figures are for. Other skills and tasks use it instead of searching the web; `stylist` is the first. For places in Korea it runs a small script, the repository's first code, because the responses fail in ways that look like success. The user's places live in a policy note.

## Problem

- **The forecast of the place was not reached.** Twelve run records from 2026-11-24 to 2026-12-03 read the weather through a web search or looked for a better source. Searches returned other years' pages, figures for a whole province, or figures that disagreed by several degrees. Each run repeated the search, and the newest ones read up to five pages for one day's range.
- **A better source exists and needs no key.** A research run on 2026-12-03 found that the Korea Meteorological Administration's site answers by neighbourhood, in under 0.1 seconds on the author's machine, with the forecast issued at 20:00 that evening.
- **Its responses can be wrong without an error.** In the same run and the checks for this proposal:
  - the hourly feed answers an unknown area code with status 200 and the forecast of a neighbourhood in Seoul;
  - the hourly feed gives a day index and an hour, not a date, and the issue time is the only anchor;
  - the area search returns at most ten neighbourhoods, in alphabetical order, so the first result for a large city can be an island at its edge;
  - the service announced the end of this feed for 2025-03-31, and it still answers. It can stop without notice.
- **A city is not one forecast.** Three neighbourhoods of one city had lows of -1, 0 and 1 degrees for the same morning.

## Goals

- A task that needs the weather gets it from one place, with the area, the issue time and the source stated.
- A response for another area, an old one, or one that cannot be read is an error and never a forecast.
- The user names a place once.

## Non-Goals

- **An API key.** The official API needs a sign-up with a phone number. It is the next step when the keyless addresses stop (D3).
- **Current observations, air quality, warnings, radar.** No record needed them.
- **A script for other countries.** A place outside Korea is looked up through the runtime's web search, as now.
- **Schedules, alerts, a cache.** Every use is a fresh request.
- **Choosing clothes or plans.** The skill reports the weather; the task that asked decides what it means.

## Requirements

- **R1: Procedure.** `skills/weather/SKILL.md` defines the stages (place, forecast, answer, record), the fallback order and the invariants. It names no runtime and no place of the user. A Claude Code adapter points at it.
- **R2: Script.** `skills/weather/kma.py` uses the Python standard library only and has three commands: `find <name>` lists areas with their codes; `hourly <code> --expect <full name> [--date YYYY-MM-DD]` prints hourly rows with real dates; `daily <code> --expect <full name>` prints one row per day. With `--date`, `hourly` prints only that date's rows, after every check on the whole feed; a date with no row fails and names the feed's last date. Without it, all rows are printed. The script writes nothing to disk and sends only the name or the code.
- **R3: Checks in the script.** `hourly` and `daily` exit nonzero and print no forecast when the area is not the expected one, when the forecast is old, or when the rows cannot be read.
  - The expected name is the area's full name and must be equal, since many cities share a neighbourhood's name. One difference is allowed: a word that repeats the word before it is ignored, since the search doubles `세종특별자치시` for Sejong and the feed does not.
  - `hourly` reads the area's name, the code in the feed's link and the issue time from the response. The name and the code must be the expected ones, and the issue time is at most six hours old. The dates are computed from the issue time, never from the day index; the day index only checks them, and `hourly` fails when it disagrees.
  - The `daily` page carries no area name, so the script searches the neighbourhood and looks for the code with that full name among the results. The search returns at most ten areas. An area it leaves out is confirmed by the name and the code in the hourly feed, whatever the feed's issue time; `daily` fails only when neither confirms the area.
  - `daily` also reads the short-term and the mid-term issue times the page states. The short-term one is at most six hours old; the mid-term one is printed without a limit, since it is issued about twice a day. A time that cannot be read fails, and the page's first day must be today.
  - `daily` reads its days from the list that the page's own script draws them from, and prints every one. Today's morning and afternoon are empty once they are over, and late in the evening both are; they are printed as `-`. A rain chance the service gives as `-` is printed as `-`. Any other value that cannot be read fails the command, and no forecast is printed.
- **R4: Policy.** `templates/weather-policy.md` starts `<area>/policies/weather.md`: a Places table (the names the user uses, the area code, the area's full name) and a Default.
  - A row and the Default are written only on the user's answer. A missing note is created from the template on that answer, and the answer to the user says so. When Default is `none` or the note is missing, the question that keeps an area also asks whether it is the place to use when a request names none.
  - A request that names no place, with no Default, gets Seoul by the neighbourhood of its city hall, and the answer says that it was assumed.
  - With no row for a place, the run uses a central neighbourhood of the place, and the answer says which and that it was assumed. A name that `find` does not match is searched again by the administrative neighbourhood it lies in, or by the central one of an island or a region.
  - When that gives no area either, or `find` fails or cannot be run, the place is looked up with the web search by its name. The `Weather:` line has `-` for its code and `find` under failures, and no row is offered.
- **R5: Sources and fallback.** The sources are `hourly`, `daily` and the runtime's web search, in this order, and what was asked decides where a run starts.
  - Hours are answered from `hourly`. A whole coming day is answered from `hourly` when it has all 24 rows of that date, otherwise from `daily`. A day five or more days ahead starts at `daily`.
  - For today, what is still ahead comes from `hourly`. The lowest and highest temperature come from `daily`, widened by the hourly rows still ahead that lie outside them; the answer then says that the two differ and gives both figures.
  - The next source is used when a command fails or cannot be run, or when its rows do not cover what was asked. Skipping `hourly` for a day five or more days ahead, or a date its feed does not reach, is not a failure in the `Weather:` line.
  - When the script cannot be run (no shell tool, or a declined call), the run goes straight to the web search, and the answer and the failures column say so. A declined command is not tried again in another form.
  - The web search prefers the national weather service's page for every place, and its figures are confirmed on the page they come from, in its own words; the answer says so when only a retelling of the page could be read.
  - The answer names the source used. When all fail, the weather is `unknown`.
- **R6: Privacy.** A street address, a person's name or text from the notes is never sent.
- **R7: `stylist` uses it.** The stylist procedure names the skill as its weather source, and the adapter's web search line goes. Its Place stays in the stylist policy and is matched to the Places table. An empty Place uses the weather policy's Default; only when there is none is the user asked, once, for the place down to the neighbourhood, and the weather skill asks nothing more in that run. This narrows R5 of `docs/changes/2026-11-24-stylist-skill.md`, which asks about every empty Place.
- **R8: Ledger.** Every run that uses the skill writes one `Weather:` line per place in its Result. A run that only answered about the weather also has `skill: weather`.
- **R9: AGENTS.md and README** list the skill, its template and the script, and no longer say that there is no code.
- **Metric:** `Weather:` lines by source used, and by failure; a line with two sources (`hourly + daily`) counts for each of them. Expected: `hourly` in nearly all.
- **Metric:** runs that still searched the web for the weather of a place in Korea. Expected: 0.
- **Observation:** after ten runs with a `Weather:` line or on 2026-12-31, whichever comes first, the author's decision record gets the observed effect.

## Decisions

- **D1: A skill of its own, not a line in the `stylist` adapter.** The author asked for it to be used wherever it is needed. A line in an adapter would reach one skill in one runtime. This reverses decision D6 of `docs/changes/2026-11-24-stylist-skill.md`, which had the adapter name the weather source: the stylist procedure now names the weather skill. The source itself can still change inside the weather skill without a change to the stylist procedure, which keeps that proposal's goal.
- **D2: A script rather than prose.** It serves an adopted principle of the author: a figure is taken from its primary source, not from a search summary. The checks in R3 are exact, the failures they catch are silent, and a feed of 30 KB should not be read into a session for a few rows. A script also runs the same in every runtime that has a shell.
  - *Revisit when* the script needs changes for the site more than twice in the observation period.
- **D3: Keyless addresses first.** They are undocumented, and one is formally discontinued. They are accepted because the script fails loudly and there are two behind it. The official API was rejected for now: it needs an account, a key kept on each machine, and a conversion to grid coordinates.
  - *Revisit when* `hourly` fails in two runs.
- **D4: The places are the user's data, the addresses are the repository's.** Which neighbourhood is home is in the policy. How the national service is read is the same for every user in the country.

## Risks

- **The site changes.** The script exits nonzero, the fallback runs, and the `Weather:` line shows it.
- **The assumed neighbourhood is not the user's.** The answer says which was used; the policy row ends it.
- **The service objects to automated reads.** `robots.txt` did not disallow these paths on 2026-12-03. A use sends a few requests: one for each command, and more for `daily`, which confirms the area (a search, and the hourly feed when the search does not confirm it) before it reads the page. Nothing polls.

## References

- Change proposal format: <https://github.com/josephjang/change-proposal>
- `docs/changes/2026-11-24-stylist-skill.md`: the first user of the weather.
- The notice that ends the feed: <https://www.weather.go.kr/plus/rss/mid-term-rss3.jsp?stnId=105>
- The official API: <https://apihub.kma.go.kr/apiInfo.do>
