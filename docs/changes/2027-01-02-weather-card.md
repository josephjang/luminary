# Change Proposal: Show a weather answer as a card

## Summary

When a person asks about the weather in general, for a place in Korea, the answer shows a card next to a short text. A card is one picture: the temperature in large type, the hours as a curve, and a week of highs and lows. What was asked decides the card: today, one other day, two days, or a longer range up to a week. A new script in the `weather` skill draws it from the forecast data that the skill already checks. The card goes into the reply to the chat that asked, in a wide shape for a desktop chat and a tall shape for Discord. A question about one thing, such as the need for an umbrella, still gets text only, and other skills receive what they receive today.

## Problem

A weather answer is text: a place, a date, figures, an issue time and a source. The reader's questions are mostly about shape. When does it get cold? Is today colder than the rest of the week? Which day has snow or rain? To answer them from text, the reader compares figures line by line, and a week is eight or more lines of them.

Many chats can now show an image in a reply. The skill does not use that, and a figure that an agent draws by hand has two other problems. It takes much longer than the answer itself, and its layout changes from one time to the next. A chart that is made for a document also reads badly at a glance: its type is small, and every value has the same weight.

One fixed picture would not solve this either. A reader who asks about tomorrow does not want the temperature of this hour in the largest type. A wide picture is hard to read on a phone.

## Goals

- A reader sees what they asked about first, and its hours and its week without comparing figures in text.
- The same forecast data and the same question give the same card.
- No figure on a card is typed by an agent.
- The user chooses the theme of the card once.
- A card is made only when a person asked about the weather in general and will see the card. Every other use gets the same answer as today.

The change serves three principles. A need is recorded before a mechanism is adopted. Code is kept in the repository, and the user's choices are kept in the notes. The general and minimal form is kept unless a recorded need asks for more.

## Non-Goals

- **Places outside Korea and web fallbacks.** Their figures come from pages that an agent reads. A card would draw figures that no script has checked.
- **Other languages than Korean.** The service gives its condition words in Korean. A card in another language needs a translation of each word and sentence, and no need for one is recorded.
- **A theme that follows the system setting.** The PNG cannot follow it, so the two forms would differ.
- **Sending the card to any other place.** The card goes only into the reply to the chat that asked. A scheduled message, a second chat or a note is a later change.
- **A card for another skill or agent.** A skill that uses the weather, such as `stylist`, needs the figures and not a picture.
- **A substitute where the chat cannot show the card.** A terminal gets no link to an image, no chart made of characters and no browser window.
- **Air quality, warnings or advice.** The card shows what the skill already reports.

## How it works

### A general question and a question about one thing

The agent takes the place and the time out of the question and looks at what is left.

- **General:** the rest asks for the weather or the forecast as a whole. Examples: "How is the weather?", "What is tomorrow's forecast?", "How does the weekend look?", "Is the weather good on Friday?"
- **One thing:** the rest names one element of the weather, or something that depends on it. Elements are the temperature, rain, snow, wind, humidity and the sky. Examples: "What is the temperature now?", "Do I need an umbrella?", "Will it snow this weekend?", "Can I dry the laundry outside?"

Four rules settle the other cases.

- A question that asks for both is general: "How is tomorrow, and do I need an umbrella?"
- A follow-up that names only a time or a place, such as "And tomorrow?", is of the same kind as the question before it.
- A question about a part of a day, such as "How is the weather tonight?", is about that day. When the chart of the card does not reach all the asked hours, the answer is text only.
- When the agent cannot tell, the question is about one thing.

### What each question gets

The asked days are the days that the question names and that are not over. "The weekend" asked on a Sunday is therefore one day, today. The next hour is the first hourly row that is later than now, and the card shows no row before it. The week block shows eight days, from today to the same weekday of the next week.

| The question is about | Top of the card | Middle | Week block |
|---|---|---|---|
| Today, now, or no time | The temperature and condition of the next hour | The next 11 hours | Compact |
| One other day, and the hourly forecast has all its 24 hours | The high, the low and the condition of that day | That day, every second hour from 0:00 | Compact, with the day marked |
| One other day, and the hourly forecast does not have all its hours | The same | None | Full, in the space of both, with the day marked |
| Two days, such as a weekend | One panel for each day: its high, its low and its condition | None | Full, with both days marked |
| Three or more days, all of them in the week block | The headline only | None | Full and largest, with the asked days marked |
| "This week" | The headline only | None | Full and largest, with the remaining days of this week marked |
| A whole week, or the coming days without a number | The headline only | None | Full and largest |
| Days of which one or more are after the last day of the week block | Text only | | |
| Only days that are over, such as yesterday | Text only | | |
| One thing | Text only | | |

A week runs from Monday to Sunday. "This week" is always the week card, also on a Saturday or a Sunday. "Next week" lies in the week block only when it is asked on a Sunday. On every other day it gets text only.

Two places in one question get one card each. The rest of this proposal calls the cards the today card, the day card, the two-day card and the week card.

### The blocks of a card

Every card is built from the same blocks, in one of two shapes. The landscape shape is 1200 by 720 units, and the portrait shape is 720 by 1280.

- **Title:** the place and the date, the headline, and on the today card and the day card one line below the headline. The title of the today card gives the date and the hour of the next hour, such as `1월 2일 토요일 13시`.
- **Top:** the largest type on the card, with an icon and the condition word. Clear space separates it from the chart.
- **Hours:** a temperature curve with a value at each point. An hour with rain or snow has an icon, and its label has the accent colour. On the day card each point stands for two hours, so it is marked when either hour has rain or snow.
- **Week:** each day has its high, its low and a bar between them, on one shared scale. The bar has a minimum length, so a day whose low is equal to its high still has one. In landscape the days are columns. The full block has an icon for each day, and the compact block has none. In portrait the days are rows, always with icons.
- **A day with rain or snow** has a band behind it. In landscape it names the half of the day, the kind and the chance, such as `오후 눈 60%` (afternoon, snow). In portrait the icon gives the kind, and the text gives only the chance. An asked day has an outline.
- **Source:** the service and the issue times. The short-term and the mid-term time are always given. When the time of the hourly forecast differs from the short-term time, the card gives all three.

The daily forecast gives two conditions for a day, one for the morning and one for the afternoon. A card shows one of them as the condition of the day:

1. The half with rain or snow. When both halves have it, the half with the higher chance, and on a tie the morning. A chance of `-` ranks lowest. The week block then names no half. When the two halves differ in kind and one of them has snow, the condition is `비/눈` with the sleet icon. Rain in one half and a shower in the other is rain.
2. Without rain or snow, the afternoon, or the morning when the afternoon is not given.
3. When both halves are missing, as late in the evening of today, the condition of the next hour if that hour is today. Otherwise the card shows `-` without an icon.

### The condition words

The script removes the spaces from a condition word and takes the first row of this table that matches. The first four kinds are wet.

| The word contains | Words of the service | Icon | Headline | Band and panel |
|---|---|---|---|---|
| `눈`, and `비` or `빗방울` | `비/눈`, `가끔 비 또는 눈`, `비 또는 눈 계속` | Sleet | `비나 눈이` | `비/눈` |
| `소나기` | `소나기` | Shower | `소나기가` | `소나기` |
| `눈` | `눈`, `한때 눈`, `가끔 눈`, `눈 계속`, `흐리고 눈` | Snow | `눈이` | `눈` |
| `비` or `빗방울` | `비`, `한때 비`, `가끔 비`, `비 계속` | Rain | `비가` | `비` |
| `흐림` or `흐리` | `흐림` | Overcast | | |
| `구름` | `구름 많음`, `구름많음` | Cloudy | | |
| `맑` | `맑음` | Clear | | |

The top of the day card shows the word of the service. A panel of the two-day card shows that word for a day on which neither the daily forecast nor an hour has rain or snow. For any other day it shows the part of the day and the word of the last column, such as `밤부터 눈` or `오후 비/눈`. `계속 눈` (snow goes on) needs wet hourly rows up to 23:00. `부터` (from), `까지` (until) and `계속` are only for a day whose hourly rows reach 23:00. With one of them, the time and the kind of the panel both come from the hourly rows that it names, and its icon shows that kind, also when the daily forecast is dry or has another kind. For a day whose rows end earlier, the panel says what the daily forecast says, such as `오전 눈`. It does the same in place of `까지` when it rains or snows again later that day, because `까지` would read as a dry rest of the day. When the daily forecast is dry in one of these two cases and the rows of the day are wet, the panel gives only their kind, such as `눈`. The portrait panel drops `부터` and keeps `까지`: `밤 눈`, but `오후까지 눈`. The words come from forecasts of January 2027 for many places. None of them held `소나기` or `빗방울`.

### The headline

The script makes the headline from rules. A wet hour or half is one with a wet condition word. The rules use these hourly rows:

- Today card: from the next hour to the end of today or the end of the chart, whichever is later.
- Day card: the 24 hours of that day, or none when it has no chart.
- Two-day card and week card: every row from the next hour on that lies on an asked day. On a week card with marked days, the headline is about those days only. On a week card without them, all eight days are asked days. The same holds for "this week" on a Sunday, because today alone leaves no later day to name.

**Step 1: rain or snow.** The script goes through the asked days in order, and the first day with a result gives the headline. A wet hourly row gives the result of its day. On a day without one, a wet half in the daily forecast gives it. For today only the hourly rows count, because the daily forecast also covers hours that are over. The today card uses only its hourly rows, those after midnight included.

| Case | Today card and day card | Two-day card and week card |
|---|---|---|
| A later row is the first wet one | `밤 10시부터 눈이 옵니다` (snow from 10 pm) | `일요일 밤부터 눈이 옵니다` (snow from Sunday night) |
| It has begun before the first row: name the last hour before a dry one | `오후 3시까지 눈이 옵니다` (snow until 3 pm) | `오늘 오후까지 눈이 옵니다` (snow until this afternoon) |
| Every row is wet | `눈이 계속 옵니다` (snow goes on) | The same, or `목요일까지 눈이 옵니다` (snow until Thursday) when a later asked day is dry |
| Only the daily forecast has it, in one half | `오후에 눈이 옵니다` (snow in the afternoon) | `일요일 오후에 눈이 옵니다` (snow on Sunday afternoon) |
| Only the daily forecast has it, in both halves | `눈이 옵니다` (snow) | `일요일에 눈이 옵니다` (snow on Sunday) |

A dry stretch shorter than six hours between two wet rows counts as wet. This also holds when the second wet row comes after the rows of the card. The rule is only for the headline and the line below it: the chart marks the hours as the service gives them.

On the two-day card and the week card, the hourly rows can end before the asked days do. When every row is wet and the rain or snow reaches the last hourly row of the forecast, the daily forecast then continues it. The headline names the last day before a day without a wet half. When the last hourly row lies on that dry day, the headline names the time of that row instead. Example: `일요일 새벽까지 눈이 옵니다` (snow until early Sunday). It says `계속` only when no asked day is dry. Dry rows at the end of the hourly forecast, fewer than six, do not end the rain or snow when the next hour lies on a day up to the last asked one and the daily forecast is wet in the half of the day that holds it: the daily forecast then continues the rows as if all were wet. When the hours of a day between the asked days show that the rain or snow ends, the daily forecast does not continue it. The headline names that end with `까지`, such as `오늘 밤까지 눈이 옵니다` (snow until tonight). Snow that runs from an unasked day between two asked days to the last row gives `월요일에 눈이 옵니다` (snow on Monday).

Rain or snow has begun before the first row when that row is wet and the row before it is not dry. For the next hour, the hours that are over decide when the forecast still has the hour directly before it. A wet next hour has then begun only when one of them is wet and fewer than six dry hours lie between the two, because a pause that short counts as wet. Just after a new issue, the forecast does not have that hour: the one issued at 14:00 starts at 16:00. A wet next hour has then begun when it is at most one hour after now. When it is later, nothing shows the time until then, and the headline takes the "from" form. The hours that are over decide nothing else. On a card for a later day, the last hour of the day before decides. When that hour is dry, the headline takes the "from" form, such as `새벽 0시부터 눈이 옵니다`.

The kind comes from all the wet rows and halves that the headline covers. For a "from" headline, these are the rows from the first wet one to the next dry stretch of six hours or more. One kind gives `비가`, `눈이`, `비나 눈이` for sleet, or `소나기가` for a shower. When they differ in kind and one of them has snow, the headline says `비나 눈이`. Rain with a shower gives `비가`. A point of the chart that stands for two hours follows the same rule.

**Step 2: temperature, when step 1 has no result.**

- On the today card, the script takes the lowest and the highest hourly temperature. It names the one that is farther from the large temperature, and on a tie the earlier one. When that temperature occurs at several hours, the first of them gives the word for the time. Examples: `밤에는 -10°까지 내려갑니다` (down to -10 at night), `오후에는 3°까지 올라갑니다` (up to 3 in the afternoon). When nothing changes, it says `기온이 -5°에 머뭅니다` (stays at -5).
- On the other cards, the script takes the lowest low and the highest high of the asked days after today, from the daily forecast. It compares the low with today's low and the high with today's high. It names the one with the larger difference. On a tie it names the low, and among equal days the first. Example on the day card: `최저 -15°로 오늘보다 4° 낮습니다` (low of -15, 4 lower than today). Example on the other two: `금요일 최고 4°로 오늘보다 7° 높습니다` (Friday's high of 4, 7 higher than today). When both are equal to today's, it says `기온이 오늘과 같습니다` (the same as today).

**Words for the time.** Hours 0 to 5 are `새벽`, 6 to 11 `오전`, 12 to 17 `오후`, 18 to 20 `저녁` and 21 to 23 `밤`. A named hour uses the 12-hour clock after that word, with `새벽 0시` for midnight and `낮 12시` for noon. The today card writes `내일` before a time of tomorrow. Without a time, `내일` takes no particle: `내일 눈이 옵니다`. The two-day card and the week card write `오늘` or the weekday. The last day of the week block has today's weekday, so its date comes first, as in `9일 토요일`.

**The line below the headline.**

- Today card: what the headline left out, then the range of the wind in the same hourly rows. After a headline about rain or snow, this is the sentence of step 2. After a headline about the temperature, it is the first rain or snow after those rows, up to the last day of the week block. Step 1 finds it, and the sentence has the form of the week card, with `내일` for tomorrow. Here a first row that is wet takes the "from" form. Without any, the line has only the wind.
- Day card: the high and the low with their names, then the range of the wind when the card has a chart.

## Requirements

- **R1: Script.** A script in `skills/weather/` draws a card as one SVG file and uses the Python standard library only. It receives the area code with its expected name, and the label of the place. It also receives the asked days or the week, the shape, the theme and the output path. It decides the card from the asked days and does not judge the question. The output path is the only place on the disk that it writes to. It prints these facts for the text and the record:
  - the card, and the hours that its chart shows;
  - the headline and the line below it;
  - the low and the high of each asked day, and the hourly temperatures of that day outside them;
  - the issue times;
  - on a failure, the reason and the source that failed.
- **R2: Nothing unchecked.** `kma.py` gets functions that return the checked values, and both its commands and the new script use them. What the commands of `kma.py` print does not change. The script always reads both the hourly and the daily forecast. Fewer than eight consecutive days from today is a failed check. Fewer than 11 consecutive hourly rows from the next hour on is one too, for every card, the week card included. So is an hour that is missing between the next hour and the last hourly row, because the headline would then join or end rain or snow on no data. When either fails a check, it writes no card and exits with an error. The answer is then the text answer, from the sources in the order that the procedure already gives. When the script cannot be run, because there is no shell tool or the call is declined, the commands of `kma.py` count as failed with it, and the text answer comes from the web search.
- **R3: Cards.** Each question gets the card, or the text only, of the table in "What each question gets".
- **R4: Blocks.** The blocks show what "The blocks of a card" says, in both shapes. The high and the low of a day always come from the daily forecast, so that the top and the week block agree. This is an exception to two rules in `skills/weather/SKILL.md`. The rule for a whole coming day prefers the hourly forecast when it has all 24 hours, and the rule for today widens the range to the hourly rows still ahead. The procedure names both exceptions, and an answer without a card keeps the rules.
- **R5: Headline.** The headline and the line below it follow the rules in "The headline".
- **R6: Words of each source.** The hourly forecast can say `밤 10시부터` while the daily forecast says `오후` for the same snow. The card keeps both and changes neither. The same holds for an hourly temperature that lies outside the low and the high of its day.
- **R7: Missing values.** A value that the service does not give is shown as `-`, never as zero.
- **R8: Conditions.** Each kind in "The condition words" has an icon. In an hourly condition, clear has a night form from 19:00 to 5:59. A condition word without an icon is shown as the word alone.
- **R9: Fit.** No text leaves the card, and none covers other text or an icon. This holds for temperatures from -30 to 45 degrees and for the longest condition words in the table, such as `비 또는 눈 계속`. The script estimates widths from a fixed table of character widths, and places each item after the one before it. Text that is too wide gets a smaller size. The guarantee is for the PNG with the fonts that the drawing names: Pretendard, and Noto Sans KR (also called Noto Sans CJK KR). The table holds the larger width of the two designs.
- **R10: Place.** The card names the place as the policy names it, with the neighbourhood. When the policy has several names for it, the card takes the one in the request, or else the first. Without a row in the policy, it names the district and the neighbourhood.
- **R11: Theme.** `templates/weather-policy.md` gets a `## Card` heading with one value: `dark`, `light` or `off`. A note without the heading, or a missing note, means `dark`. The procedure reads the value and changes it only on the user's word.
- **R12: When.** A card is made only when all of these are true. Otherwise the script is not run.
  - A person asked in the chat, and the request was only about the weather. A call from another skill or agent and a scheduled run do not count.
  - The question is general, as "A general question and a question about one thing" defines it.
  - The place is in Korea, the configured language is Korean and the theme is not `off`.
  - The chat that asked can show the card.
- **R13: Where.** The card goes into the reply to the chat that asked, and to no other place. The procedure names no runtime. The Claude Code adapter says how to recognize each chat below and how to show a card there. In every other place, a terminal tab of these apps included, there is no card. The same holds when the adapter cannot tell, and in a runtime without an adapter.

  | Chat that asked | Shape | What the reply holds |
  |---|---|---|
  | An agent tab of LeapMux | Landscape | The PNG, with a link that opens the SVG |
  | An Orca chat | Landscape | The PNG in an inline visual |
  | A Discord channel or direct message | Portrait | The PNG as an attachment, without the SVG |

  A message that arrives from Discord is answered in Discord, whatever app the session runs in.
- **R14: Both forms.** The adapter renders the PNG from the SVG with `rsvg-convert`, at twice the size of the drawing. Without `rsvg-convert`, LeapMux and Orca show the SVG, and Discord gets no card. The files are written to a directory for temporary files, never into the notes or a commit.
- **R15: Text next to a card.** The text is one or two lines of conclusion, then the place and the area, the date, the issue times of the card and the source. The area is its full name, because the label on the card does not name the city. The text also says when the area was assumed. Its figures are those that the script prints for the card that it drew. The low and the high of a day are the daily ones, for today as well. When an hourly temperature of an asked day lies outside them, the text says that the two sources differ, with both figures. This holds on every card, also on one without a chart. For today only the hours still ahead count.
- **R16: Text without a card.** The answer is the same as before this change.
- **R17: Record.** The form of the `Weather:` line does not change. A card with a chart has the source `hourly + daily`. A card without one has `daily`, or `hourly + daily` when its headline comes from an hourly row or the text names an hourly temperature. When the hourly forecast failed, there is no card, and `hourly` goes under failures. A run with `skill: weather` also writes one `Card:` line for each place. It names the card and its shape, or `none` and the reason. The reasons are the conditions of R12 and the other text-only rows of the table in R3. Asked hours outside the chart, a failed check, a script that could not be run and a missing renderer are also reasons.
- **R18: Tests.** Tests with fixed data and without the network cover every card in both shapes, every case of the headline, missing values and a failed check. They also compare the estimated boxes of all items, at -30 and 45 degrees and with the longest condition word. Other tests cover the light theme and an unknown condition word. One test shows from saved responses that the output of the `kma.py` commands is unchanged.
- **R19: Documents.** README and AGENTS name the script, the card and the `Card:` line. AGENTS adds this proposal to the documents of the skill. The `requires:` line of `skills/weather/SKILL.md` names what a card needs.
- **Metric:** general weather questions that met R12 and got the card of R3, from the `Card:` lines. Answers after a failed check or without a renderer are left out. Target: all of the others.
- **Metric:** cards made when R12 was not met. Target: none.
- **Metric:** corrections about a card, or about a card that was missing or not wanted. Target: none after the first five cards.
- **Observation:** after ten direct weather answers with a card, or on 2027-01-31, whichever comes first, the author's decision record gets the observed effect.

## Decisions

- **D1: A script with fixed blocks.** The rejected alternative was a card that an agent draws on request. Drawing takes much longer than the forecast, the layout drifts, and typed figures can be wrong. One fixed layout for every question was also rejected, because it puts the wrong figure in the largest type. Revisit when users ask for a figure that no block holds.
- **D2: A card for every general question, and for no other.** A card only on request was rejected: the user would have to ask each time for what the policy can say once. A card for every weather question was rejected too. "Do I need an umbrella?" has an answer of one line, and a card makes the reader search for it. Revisit when users turn the card off, or ask for one after a text answer.
- **D3: One SVG drawing, and a PNG from it.** One drawing gives both forms. The reply shows the PNG, because its font is fixed where it is made. The SVG stays sharp at any size and takes its font from the viewer's device. An HTML page was rejected: it adds a second layout, and a chat such as LeapMux shows it only in a separate tab. PNG alone was rejected because it blurs when it is enlarged. Discord is the exception, because it shows an attached SVG as a file and not as a picture. Revisit when users open only one of the two.
- **D4: A dark card by default.** Light was the alternative. The choice is a preference, so the policy can change it.
- **D5: No card rather than a partial card.** A card without its week or its hours after a failed check would look like a complete forecast. The text answer already has a way to say what is missing. A day that the hourly forecast does not reach is different: nothing failed, and the card for it has no space for hours.
- **D6: Nothing replaces the card where it cannot be shown.** The rejected alternatives were a link to a file, a chart made of characters and opening a browser. Each makes the reader do more than reading the text answer, or adds length to it. Revisit when users of a terminal ask for a picture.
- **D7: The chat decides the shape.** Discord is often read on a phone, where the type of a wide card is too small. One shape for all chats was rejected, because a tall card fills more than the height of a desktop chat. The reader's device would be the better test, but a runtime does not know it. Revisit when a chat tells which device reads it.
- **D8: The words of each source stay.** Changing `오후` to `밤` in the week block would put a word in the daily forecast that the service did not give. Leaving the hour out of the headline would hide the most useful fact. A reader can see two different words for one snow, and that is accepted.
- **D9: The headline compares another day with today.** The high and the low of an asked day are already in large type, so repeating one adds nothing. The comparison says what the reader would otherwise work out from the week block. Always naming the high was the simpler alternative.
- **D10: The script prints the facts for the text.** Running the commands of `kma.py` again for the text was rejected. A new forecast can be issued between two reads, and the text and the card would then differ.
- **D11: A card shows the daily low and high, also where a text answer uses the hourly ones.** The alternative was the hourly range at the top of the day card. The same card would then show two lows for one day, because the week block has only the daily forecast. The cost is that a card and a text answer can differ, for today and for a coming day. The text next to the card says so.
- **D12: Panels for two days only.** Three panels in landscape were the alternative. They do not fit in portrait, so the same question would look different in Discord. Long condition words also leave little space in two panels. The week block already puts the days side by side. Revisit when users ask for a larger view of three days.
- **D13: No card when an asked day is after the week block.** A week card with the days that it holds was rejected, because a reader who sees only the card misses the others. A week block that starts later was rejected too. Today would leave the card, and the last day of "next week" is not always in the forecast. The cost is that "next week" nearly always gets text only. Revisit when users ask for that card.
- **D14: `rsvg-convert` is the only renderer.** An installed Chrome or Chromium as the second choice was rejected. It would help only Discord, because the other two chats can show the SVG. Every card would also have to be checked in two renderers. Revisit when a machine that answers in Discord cannot have `rsvg-convert`.

## Risks

- **The agent misjudges a question.** The cost is one card too many or too few, and the text answers the question in both cases. The `Card:` line shows it.
- **The hourly feed has no guarantee.** When it stops, no card can be made, also for a day that needs only the daily forecast. This is accepted for one simple rule, and the text answer has its fallbacks.
- **The PNG needs `rsvg-convert` on the machine.** LeapMux and Orca show the SVG without it, and Discord gets text only. The text answer is complete without either.
- **A machine without the preferred font renders a plainer PNG.** The drawing names fallback fonts that hold Korean.
- **A new condition word from the service has no icon, or is not recognized as rain or snow.** The word is still shown on the card.
- **A headline made by rules can miss what matters on an unusual day.** It names only the first rain or snow. The other days are marked in the week block, and the text is next to the card.
- **The card names the user's place.** On LeapMux and Orca the files stay on the machine until they are removed. On Discord the picture stays in the chat, where its members can see it. The text answer names the same place there.
- **Chats show images in different ways, and they change.** The knowledge is in the adapter, not in the script.
