# Reliability policy for AI-assisted optimization work

Team: <name>. Owner: <role>. Version 1, adopted <date>. Review every
six months, or after any incident in section 7.

## 1. Scope
Every model, script or report that informs a decision, whether or not
an AI assistant was involved. Exploratory notebooks are out of scope
until their results are shown to anyone outside the team.

## 2. What an assistant may do
- Draft text, formulations, code, tests and summaries.
- Never: approve a release, sign off a check, choose a fairness
  criterion, or receive confidential data except as in section 4.

## 3. What every release needs (aior.risk.release)
- Data validated by rules in code, with a change log.
- An independent checker written from the brief, not from the model.
- A known solution, a bound or an exact method on small cases.
- Tests that run in one command.
- Every AI-drafted artifact named, with the check that covered it.
- Limitations stated. An approver who is not the author.

## 4. Confidential data and outside services
- Classify data before use: public, internal, confidential.
- Confidential data goes to an outside service only obfuscated, with
  the leak check run on the exact text sent, or not at all.
- Prefer describing the structure with synthetic data.
- Record the service, model and date of every exchange that carried
  project data.

## 5. Fairness
- For any allocation, schedule or roster that affects people or
  customers, report at least one fairness measure beside the cost.
- The criterion is chosen and signed by the decision owner, never
  by the modeler or an assistant alone.

## 6. Provenance and licenses
- Every file is the team's, third-party (with source and license) or
  AI-drafted (marked or listed in the manifest).
- Dependencies come from the lock file only.

## 7. Incidents
- A defect found after release is logged with the step that
  introduced it and the check that should have found it.
- The risk register is updated within a week.
