# weather: a card for a general question

This is the branch of the weather procedure for a question that met every condition of section 2 in `skills/weather/SKILL.md`. The script `skills/weather/card.py` reads the forecast, decides the card from the asked days, draws it, and prints every figure that the answer needs. Its rules are in `docs/changes/2027-01-02-weather-card.md`.

When a step below ends in "no card", go to section 3 of `skills/weather/SKILL.md` and answer with text, as if no card had been tried. Only a script that cannot be run is different: section 2 says where to go then. Keep the reason for the `Card:` line.

## 1. The asked days

The asked days are the days that the question names and that are not over. "The weekend" asked on a Sunday is therefore today only. A week runs from Monday to Sunday. The script can show eight days, from today to the same weekday of the next week.

| The question is about | Days for the script |
|---|---|
| Today, now, or no time | none of the options |
| One other day, or two or more days that are all among the eight | `--days <YYYY-MM-DD> <YYYY-MM-DD> ...`, every asked day |
| "This week", also on a Saturday or a Sunday | `--this-week` |
| A whole week, or the coming days without a number | `--week` |
| Days of which one or more are after the eight, such as "next week" on any day but a Sunday | no card |
| Only days that are over, such as yesterday | no card |

A question about a part of a day, such as "tonight", is about that day. Two places in one question get one card each.

## 2. Draw it

`python3 skills/weather/card.py <code> --expect '<full name>' --place '<label>' --output <file.svg> --shape <landscape or portrait> --theme <dark or light>`, with the days from the table.

- The label is the name of the place in the policy, with the neighbourhood: for a row with the name `시청`, `시청(명동)`. Of several names, take the one in the request, or else the first. Without a row, it is the district and the neighbourhood: `중구 명동`.
- The adapter gives the shape and the directory. Use a new file there each time, never one in the notes or in a commit. The policy's Card gives the theme.
- When the script exits with an error, there is no card. The reason is the line that it printed.
- When the script cannot be run, because there is no shell tool or the call is declined, there is no card. The reason is that the script could not be run. The commands of `kma.py` count as failed with it, because they read the same forecast. Go straight to the web search in section 3 of `skills/weather/SKILL.md`, and say in the answer and under failures in the `Weather:` line that the script could not be run. Do not try the declined call again in another form.
- When the question was about a part of a day, compare its hours with the `chart:` line. When the chart does not reach all of them, there is no card.

Then render the file and put it into the reply as the adapter says. When the adapter says that the chat needs a renderer and the machine has none, there is no card.

## 3. The text next to it

Write one or two lines of conclusion, then the place and the area, the date, the issue times and the source. The area is its full name, the one given to `--expect`: the label on the card does not name the city. Say so when the area was assumed. Every figure comes from the lines that the script printed for this card. Do not run `kma.py` for it, because a new forecast can be issued between two reads.

- The low and the high of a day are those of its `day:` line. They come from the daily forecast, for today and for a coming day. Two rules in section 3 of `skills/weather/SKILL.md` are therefore not used next to a card: the one that takes a whole coming day from `hourly`, and the one that widens today's range to the hourly rows. This keeps the text and the card equal.
- A `day:` line can end with an hourly temperature outside that range. Say then that the two sources differ, with both figures. This holds for every asked day and on every card, also on one without a chart. For today the script counts only the hours still ahead.
- The `issued:` line has three times. Give all three, or the first two as one when they are equal.

In the `Weather:` line, the source is the `source:` line. When that line says `daily` and the text names an hourly temperature from a `day:` line, the source is `hourly + daily`. The times are those of that source in the `issued:` line.
