# Prompts for the coding agent (Antigravity CLI)

These are the planned instructions for the agent. They are part of the approved inputs (tag `spec-1.0`), so the report can compare what we asked with what the agent did.

How to use them:
- Start `agy` from the repository root, so that it reads `AGENTS.md`. Write down the model shown by `/model`.
- Send the prompts in order. Replace the parts in `<angle brackets>`. One session per step is fine; `agy -c` resumes the last conversation.
- Shell commands ask for permission. Choosing "always allow in this conversation" is fine for `python -m pytest`. Approve `git merge`, `git tag` and `git push` one at a time: these prompts are part of our review gate. Never start `agy` with `--dangerously-skip-permissions`.
- After each answer, review the work (implementation-plan.md §4.11 and the "Verify" list of the step), save the evidence, and only then send the approval prompt.
- Copy every prompt you actually send, including the ones you change and the extra feedback prompts, with the relevant part of the answer, into `evidence/prompts/`.

## P0 — Read the inputs and list ambiguities (no code)

```
Read AGENTS.md, requirements.md and implementation-plan.md completely, and look at the files in acceptance/inputs/ and acceptance/expected/.
Do not create, change or delete any file, and do not run any git command that changes the repository.

Answer with:
1. A summary of what you will build, in at most 8 bullet points.
2. Every ambiguity, contradiction or missing piece of information you find, each with its requirement ID (R-xx, AE-xx) or plan section and a concrete proposal to resolve it.
3. Risks you see in the plan (design, Docker, Git workflow), including anything you cannot do in this environment, for example if git or Docker is not available to you.
4. The exact git commands you will use to create a feature branch, commit as the agent and merge after approval, following AGENTS.md §3.
Then stop and wait for my answer.
```

## P1 to P7 — One prompt per plan step

Send the prompt of a step only after the previous step has been merged.

### P1 — Step 1

```
Start plan step 1, "Skeleton and command-line options" (implementation-plan.md §5).
1. Make sure the branch develop exists and is checked out, then create feature/01-skeleton from it.
2. Implement only what step 1 lists, with its tests. Make small commits as the agent (AGENTS.md §3).
3. Run the "Verify" commands of step 1 and the checks in AGENTS.md §4, and paste their real output.
Do not merge. Wait for my review.
```

### P2 — Step 2

```
Start plan step 2, "Data model, errors and record validation" (implementation-plan.md §5).
1. Check out develop, confirm that it contains the merge of step 1, and create feature/02-validation from it.
2. Implement only what step 2 lists, following the interfaces in §3. Write one test case per row of requirements.md §7.1, with the expected values taken from that table.
3. Commit as the agent. Run the "Verify" commands of step 2 and the checks in AGENTS.md §4, and paste their real output.
Do not merge. Wait for my review.
```

### P3 — Step 3

```
Start plan step 3, "Readers and reader factory" (implementation-plan.md §5).
1. Check out develop, confirm that it contains the merge of step 2, and create feature/03-readers from it.
2. Implement only what step 3 lists, following the interfaces in §3. Include the contract test parametrised over both readers (plan §4.3) and one test per row of requirements.md §7.2.
3. Commit as the agent. Run the "Verify" commands of step 3 and the checks in AGENTS.md §4, and paste their real output.
Do not merge. Wait for my review.
```

### P4 — Step 4

```
Start plan step 4, "Aggregation and analyser" (implementation-plan.md §5).
1. Check out develop, confirm that it contains the merge of step 3, and create feature/04-analyser from it.
2. Implement only what step 4 lists. The analyser tests must use a fake reader factory with an in-memory reader, not files (plan §4.5).
3. Commit as the agent. Run the "Verify" commands of step 4 and the checks in AGENTS.md §4, and paste their real output.
Do not merge. Wait for my review.
```

### P5 — Step 5

```
Start plan step 5, "Exporters" (implementation-plan.md §5).
1. Check out develop, confirm that it contains the merge of step 4, and create feature/05-exporters from it.
2. Implement only what step 5 lists, following the interfaces in §3 and the formats in requirements.md R-09 and R-10.
3. Commit as the agent. Run the "Verify" commands of step 5 and the checks in AGENTS.md §4, and paste their real output.
Do not merge. Wait for my review.
```

### P6 — Step 6

```
Start plan step 6, "Command-line integration and end-to-end tests" (implementation-plan.md §5).
1. Check out develop, confirm that it contains the merge of step 5, and create feature/06-cli from it.
2. Implement only what step 6 lists, with end-to-end tests for AE-01 to AE-15 that read acceptance/inputs/ without modifying it.
3. Commit as the agent. Run the "Verify" commands of step 6, including python acceptance/check_acceptance.py --local, and the checks in AGENTS.md §4. Paste their real output.
Do not merge. Wait for my review.
```

### P7 — Step 7

```
Start plan step 7, "Docker image and README" (implementation-plan.md §5).
1. Check out develop, confirm that it contains the merge of step 6, and create feature/07-docker-readme from it.
2. Write the Dockerfile, .dockerignore and README.md described in step 7 and requirements.md R-17 to R-19.
3. Commit as the agent. Run the "Verify" commands of step 7 and the checks in AGENTS.md §4, and paste their real output. If you cannot run Docker, say so instead of reporting results.
Do not merge. Wait for my review.
```

## A — Approve and merge a feature branch

```
APPROVED feature/<NN-slug>.
Merge it into develop with --no-ff as the agent. Use two -m options: "Merge feature/<NN-slug> into develop (step <N>)" and "Reviewed-by: <name>".
Then paste the output of: git log --oneline --graph --decorate -n 20
Do not push.
```

## F — Feedback when something is wrong

```
We found a problem in <branch> during <our review | acceptance check AE-xx | the test run in Docker>.
- Requirement: <R-xx, quoted>
- Expected: <what the requirement says>
- Actual: <command and its real output>
Do not change requirements.md, implementation-plan.md, AGENTS.md or anything in acceptance/.
1. Explain the likely cause.
2. Add or correct a test that fails because of this problem, and show it failing.
3. Fix the code, then show that test passing and the full test run.
Commit as the agent with a "fix:" message that cites <R-xx>. Do not merge. Wait for my review.
```

## R — Release 1.0.0

```
Steps 1 to 7 are merged into develop. Start release 1.0.0 (implementation-plan.md §5, step 8):
1. Create release/1.0.0 from develop.
2. Set __version__ = "1.0.0" in sales_analyser/__init__.py and commit it as the agent.
3. Run docker build -t sales-analyser:1.0.0 . then docker run --rm sales-analyser:1.0.0 and docker run --rm sales-analyser:1.0.0 python -m pytest -q
4. Paste the real outputs and the checks in AGENTS.md §4.
Then stop. We will run our own acceptance checks before anything is merged.
```

```
APPROVED release/1.0.0.
1. Check out main and merge release/1.0.0 with --no-ff as the agent. Use two -m options: "Release 1.0.0" and "Reviewed-by: <name>".
2. Create the annotated tag v1.0.0 on that merge commit as the agent, with the message "Release 1.0.0".
3. Check out develop and merge release/1.0.0 with --no-ff as the agent, with the message "Merge release/1.0.0 back into develop".
4. Paste the output of: git log --oneline --graph --decorate --all -n 40
Do not push.
```

## C — The v1.1 change

After we have committed requirements.md v1.1, implementation-plan.md v1.1 and the AE-17 files on `feature/09-<slug>` and tagged `spec-1.1`:

```
We revised the approved inputs on branch feature/09-<slug> (tag spec-1.1): requirements.md v1.1 adds R-20 and AE-17, implementation-plan.md v1.1 adds step 9.
Check out feature/09-<slug> and read the changes with: git diff spec-1.0 spec-1.1
List any ambiguity before writing code. Do not change any file yet. Wait for my answer.
```

```
Implement step 9 on feature/09-<slug>; do not create another branch. Same rules as before: expected values from the requirements, commits as the agent, the "Verify" commands of step 9 and the checks in AGENTS.md §4 with their real output.
Do not merge. Wait for my review.
```

Then use prompt A for `feature/09-<slug>`, and prompt R with version 1.1.0 and tag `v1.1.0`.

## H — Hotfix (only for a defect found in a released version)

```
We found a defect in the released version v<X.Y.Z>: <description and evidence>.
1. Create hotfix/<X.Y.Z+1> from main.
2. Add a test that fails because of the defect and show it failing; fix the code; show the full test run passing.
3. Set __version__ = "<X.Y.Z+1>", commit as the agent, and wait for my review.
After my APPROVED: merge into main with --no-ff, tag v<X.Y.Z+1>, merge into develop with --no-ff, all as the agent. Do not push.
```
