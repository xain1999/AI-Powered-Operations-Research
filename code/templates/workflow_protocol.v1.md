# Protocol: comparing traditional and AI-augmented model development

## 1. Question
Does using <assistant, version> change <time | defects | cost of the
decision> when <team> builds <kind of model> for <kind of problem>?
One question per study. Write it before any task is run.

## 2. Tasks
- A pool of at least 8 tasks of the kind the team really does, each
  with a written brief, data, and acceptance tests written before
  the study by someone who will not take part.
- Each task has a hidden checker (independent of any solution) and a
  reference cost, so that a wrong model cannot pass by being fast.

## 3. Assignment
- Randomize each task to arm A (no assistant) or B (assistant
  allowed) per person, balanced so everyone works in both arms.
- Record the order and alternate it across people (crossover).

## 4. What is recorded for every task
- Wall-clock time from brief to first submission that passes the
  acceptance tests, and to the final submission.
- Defects found, each with the step where it was introduced, the
  check that found it, and the step where it was found.
- Defects that escaped: found by the hidden checker after
  submission.
- The assistant's model and version, prompts used (by id and
  version), and the date. Without these the result cannot be
  compared with any other.

## 5. Analysis, fixed in advance
- Main measure: <one of the above>. Effect = ratio of geometric mean
  times, B/A, with a 90% interval by bootstrap over tasks.
- Escaped defects compared as counts per task in each arm.
- Report every task, including those abandoned, and every deviation
  from this protocol.

## 6. What may be claimed
Only the measured effect, for these tasks, people, tools and dates.
Not a percentage for "AI" in general, and not a time saving for work
that was not measured.
