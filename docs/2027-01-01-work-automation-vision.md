# Luminary: vision and design principles for work automation

Luminary is a personal agent that keeps its user's context in the user's own notes. This note says what Luminary aims for when it automates the user's work, and which process the work goes through. It also defines the concepts that the process uses. It does not say which features to build, or in which order.

Status: This note gives the thinking of 2027-01-01. Later designs and change proposals start from it. A statement in this note is not a decision to build something: a feature still needs a recorded need and a change proposal. We do not edit this note when the thinking changes. A later note with its own date replaces it. The section "Concepts" defines the terms.

## Vision

**The user's important work does not stop when the user is busy. People and agents share the work, and the user decides its direction.**

The vision has two parts. Work moves without depending on the user's memory and attention, and the user keeps control of the direction of their own work. Automation that asks the user about everything fails the first part. Automation that tells the user nothing fails the second part.

The user decides the direction because the process exists for that user's purposes. The reason is not that a person judges better. These are questions of direction:

- What is this work for?
- Which kinds of work does the user delegate to an agent?
- What may go out in the user's name?

The user does not have to answer these questions for each piece of work. An answer, once given, applies to later work of the same kind.

## The problem and the premise

The problem: agents already do single pieces of work quickly, but the user connects one piece to the next. The user notices the work, gives it to an agent, checks the result, and takes up unfinished work again the next day. Faster agents do not change this. Work waits for its turn with the user, and it stops when the user is busy with something else.

The premise: when the process has the four properties below, work can move on while the user is not looking.

- Work carries its own purpose and state. Anyone can take it over.
- The record shows who decided what, and why. The user can check a decision later and reverse it.
- The user sets what is delegated to an agent, on the basis of the record.
- Work that is hard to undo happens only within what the user permitted.

## The process of work

This process is not new. It comes from three methods that are already in wide use. Each method explains a different part in detail, so this note takes a different part from each.

- **GTD** gives the frame, with its [five steps](https://gettingthingsdone.com/five-steps/). A person captures what has their attention, clarifies what it means, organizes it, reflects on it often, and engages with it.
- **PMI** gives the way to take work in, with [Intake Work](https://www.pmi.org/disciplined-agile/ongoing-goals/intake-work). A team examines incoming work and, if the work is ready, prioritizes it and puts it on the backlog. Those who do the work decide how to take it in, and they take in what their capacity allows.
- **Kanban** gives the way to bring accepted work to its end, with the [Kanban Guide](https://kanbanguides.org/english/). The guide defines when work starts and finishes, and limits the work in progress. It also has people look after blocked and aging work, and improve the process itself.

| Stage | Questions it answers | What it leaves | Source |
|---|---|---|---|
| Capture | Is all the material that may hold work collected? | Material | GTD |
| Clarify | Does the material hold work the user could take on? Is the work clear enough to take on? Is it taken on? | Work with a decision | GTD, Intake Work |
| Organize | Why is the work done, and when is it finished? Who holds it? What comes first? | Purpose, completion condition, holder, order | GTD, Intake Work |
| Engage | Is there capacity to start something new? What is the next action? | Result, questions, the point to resume from | GTD, Kanban |
| Check | Does the result meet the completion condition? May it go outside? | A checked result | Added by this note |
| Reflect | Which work has stopped or aged? What must change in the process? | Work to decide again, corrected rules | GTD, Kanban |

```mermaid
flowchart TB
  C["Capture"]
  J["Clarify"]
  O["Organize"]
  D["Engage"]
  K["Check"]
  R["Reflect"]
  C -->|"material"| J
  J -->|"accepted work"| O
  O --> D
  D -->|"result"| K
  K -->|"corrections"| D
  R -.->|"snoozed work"| J
  R -.->|"stopped work"| O
```

Figure 1. The process of work. A solid line is the path of one piece of work. A dotted line is work that Reflect sends back to an earlier stage. Reflect is not the last stage: it looks at all the work at set times. Declined work ends at Clarify, and checked work ends at Check. The figure leaves out the questions that come up during Engage, and their answers.

### What each stage keeps to

- **Capture** does not judge. Keeping the two apart means that less work is missed on a busy day.
- **Clarify** looks at whether the work is ready before it is taken on. Work is ready when it is clear what would finish it. Work that is not ready is explored further, divided, or handed back to the one who asked.
- **Organize** looks at the capacity. In the process of one person, the scarce things are the user's attention and the usage limits of the agents.
- **Engage** finishes started work before it starts new work. New work starts only when there is capacity. Work that waits for the user also counts as work in progress.
- **Check** compares the result with the purpose and the completion condition of the work.
- **Reflect** looks at both the work and the process. It gets stopped work moving again, and it corrects the rules and the delegation on the basis of the record.

Not all work goes through the six stages with the same weight. Work that takes a moment can be finished while it is clarified.

### What is different from the three methods

Intake Work is for a team, and GTD is for one person. This note is about a process that one person shares with agents, so it changes four things.

- **There is no fixed entry point.** One person's work is spread over the systems of several organizations, meetings and messages. The people who ask cannot be made to submit it in one place. So the process reads material to find the work.
- **Each question has its own holder.** In GTD one person does every step. Here a person or an agent can answer each question, also within one stage.
- **Check is added.** People can check their own work while they do it. When work is shared, somebody has to decide whether to take the result of the other side.
- **No common score sets the priority.** Nobody else has to agree with the criteria. The user's own purposes and context set the priority.

## Concepts

This section defines the words of the process, so that this note and later designs use the same words. A design decides the form and the place in which a concept is recorded, and what implements it.

### The work

- **Material**: what is read to find work, such as minutes, messages or a report.
- **Origin**: the place where the work is already written down, such as an issue, an action item in minutes, or the message that asks. Material can be the origin itself, or it can point at an origin elsewhere.
- **Task candidate**: one piece of work, found in material, that the user could take on. It points at its basis in the material and at its origin. It is not the user's work yet.
- **Task**: one piece of work that has been taken on. It has a purpose, a completion condition, a holder and a state. Taking it on does not mean that it is done today, or that the user does it personally. The user can also create a task directly, without a task candidate.
- **Purpose**: the reason to do a task. Several tasks can share one purpose. A purpose comes from the direction that the user decides.

### The decisions

- **Question**: what the holder of a task asks because they cannot decide it alone. A notice that needs no answer is not a question.
- **Answer**: the decision on a task candidate or on a question. A task candidate has three answers. `accept` takes the work on, `snooze` leaves the decision for later, and `decline` does not take the work on.
- **Record**: who decided what and why, and what happened. It is the basis of later decisions and of each change to the delegation.

### Who does the work

- **User**: the person whose work the process handles.
- **Agent**: an AI that holds a role in the process on behalf of the user.
- **Role**: answering one question of the process, or doing the work of its stage. Deciding whether to take work on and checking a result are examples.
- **Holder**: who actually does a role or a task. The holder is a person or an agent, and can change while the work goes on.
- **Delegation**: which roles an agent holds for which kinds of work.
- **Session**: one run in which an agent works. One task can take several sessions.
- **Coordinator**: the holder of Organize and Reflect. The coordinator decides what comes first and who does it, and gets stopped work moving again. The problem above is that the user is the coordinator today. The word names a role, not one program.

### The boundary

- **Inside**: what only the user and the user's agents see. Research and drafts are inside.
- **Outside**: what other people, or their agents, receive. What goes outside becomes material in the process of the one who receives it.

### An example

This example is invented. The minutes of a meeting say that the user will send a comparison of two products.

1. (Capture, Clarify) An agent reads the minutes and finds the task candidate "Send the comparison". It points at the line in the minutes.
2. (Clarify, Organize) The answer is `accept`, so the work becomes a task. Its purpose is to help the other side choose a product. It is finished when the other side has the comparison. The holder is an agent.
3. (Engage) While it writes the draft, the agent cannot decide whether to include prices. It leaves a question, and continues with the parts that do not depend on prices.
4. (Engage) The user answers that prices stay out. The record keeps this answer for the next comparison. Another session takes the task over and finishes the draft.
5. (Check) Sending the comparison takes it outside. This kind of work is not delegated yet, so the user checks the comparison before it goes out.
6. (Reflect) Later comparisons go out without a correction by the user, and the record shows it. The user then decides whether to delegate this check to an agent.

## Design principles

Each principle has three parts: a short statement in bold to compare a design with, its reason, and what it does not permit. A principle describes the automation as it must be, not as it is.

### How work comes in

#### 1. Work is found, not submitted

**The process finds work in the material that the user already receives.**

A promise made in a meeting, an unanswered message and a problem without an owner do not arrive on a form. If the user has to copy them, most are missed on the busiest days. Work that is found must point at its basis. This principle does not permit a process that works only when the user registers all the work. It also does not permit work that an agent thought of to be shown as work that was found.

#### 2. Found work is not accepted work

**A task candidate becomes a task only after somebody decides to take it on.**

An agent can find much more work than a person can. If everything found becomes work to do, the result is one more list that nobody reads. Not taking work on is also a decision, and a person who waits may still need a reply. This principle does not permit the number of found pieces of work to count as a success.

### Who does it

#### 3. No role is assumed to belong to a person

**Define the role first, and choose its holder separately. Where a person holds a role, there is a reason.**

Finding work, deciding to take it on, ordering it, doing it, checking it and reflecting on it are all roles. A person or an agent can hold each of them. That a person does it today is not a reason. There are three reasons for a person to hold a role:

- Only that person can do it. A conversation in person is an example.
- The user decided to do it personally.
- There is no record yet that the agent's judgment can be trusted. This reason can go away as the record grows.

Work goes both ways. When an agent reaches a part that only a person can do, it gives that part to the person. The one who sends or receives a request can also be an agent. This principle does not permit a design that adds a person's check without its reason. It also does not permit an agent to do what the user decided to do personally.

#### 4. The delegation changes with the record

**Delegate first the kinds of work in which the agent's judgment matched the user's. Take a kind back when they differ.**

The user does not have to decide once, at the start, how much to delegate. When an agent writes down its own judgment first and compares it with the user's, the record shows what can be delegated. The harder an error is to undo, the more record is needed. This principle does not permit an agent to widen its own authority. It also does not permit an agent's confidence to replace the record.

#### 5. The user's answer also serves later work

**The same question is not asked twice.**

If an answer serves only the work at hand, more automation means more questions. When the record keeps an answer as the basis of the next judgment, using the process also improves it. This principle does not permit an answer that is used once and lost.

### How work moves

#### 6. Work outlives the session

**The center is the task and its purpose, not the session.**

A session is needed only while the work is being done. The task must hold why it is done, when it is finished and how far it has come. Then another session, another agent or a person can take it over. If only the session holds this, the user cannot close the session, and the list of sessions becomes the task list. This principle does not permit work that can continue only while one certain session is open.

#### 7. When one piece of work waits, the rest moves

**Only the part that needs the user's answer waits for the user.**

Work that does not depend on the answer continues. A question carries its situation, its options and a recommendation, so that the user can answer without finding the context again. Something the user only needs to know is not made into a question. This principle does not permit a question that the user finds only by opening sessions one by one.

#### 8. Free inside, careful at the boundary

**The check is where work is hard to undo, not where it starts.**

Research and drafts inside can be thrown away when they are wrong. What goes outside is hard to take back, and it is new work for the one who receives it. Examples are sharing a result, asking somebody for something, and creating work for somebody else. At first the user checks these, and the boundary widens step by step under principle 4. This principle does not permit a process that asks for permission at every start. It also does not permit anything to go outside beyond what the user permitted.

#### 9. Connect the origins, do not replace them

**The origin is where the work is already written down. The process adds only what the origin lacks.**

The systems of organizations, minutes and messages already hold the work. A list that copies them soon differs from them. The process of one person fills in what is missing between the origins: why the work is done, who holds it, and where to resume. This principle does not permit a design in which the user has to correct the same work in two places.

## Open questions

- How much must the user know about work that an agent took on and finished alone? Telling everything takes attention, and telling nothing shows errors late.
- May another agent check an agent's judgment? If so, for which work?
- Is it always good to follow the user's past choices? An agent can then miss what the user misses.
- Does it count as a match when the user simply follows the agent's recommendation?
- When agents can do much work, what keeps unnecessary work from growing?
- Is a separate unit needed to group tasks with the same purpose? If so, who groups them?
- When one user's work is divided, for example between a job and private life, how much of it must be seen together?
