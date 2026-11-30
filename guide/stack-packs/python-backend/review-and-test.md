# Python backend: extra checks for review and for tests

For the reviewer's checklist (`.claude/agents/reviewer.md`, after item 11) and the proof table of `verification-before-completion`, added in a `/claude-setup` session; an item for one repository only goes into its `kb/repos/<repo>.md` §Conventions. They add to the general review and test rules of the setup; they do not repeat them.

Like the conventions block, the text between the markers names no task ID, no agent and no AI tooling.

<!-- BEGIN: the lines for the reviewer and for the proof table -->

## Review checklist

Checked on every change, on top of the conventions above. A finding names the file and the line.

1. Layering: no query or business rule in a handler; no call from a repository up into a service, or from a service into a handler.
2. Defaults: no mutable default argument.
3. Resources: files, database sessions and network clients are opened in a `with` block or closed on every path.
4. Optionals: a value that can be `None` is narrowed before an attribute is read.
5. Types: no new bare `Any`; every new `# type: ignore` names its error code and its reason.
6. Errors: no bare `except:`, no swallowed exception; a re-raise keeps its cause with `from`; only the boundary turns an exception into a response, and the response carries no exception text or stack trace.
7. Queries: no SQL built by joining strings; no relation loaded row by row in a loop or while a response is serialised; a new filter or sort column was considered for an index.
8. Transactions: several related writes run in one transaction opened by the service.
9. Input and output: every input field has a type and bounds in the request schema; the response schema lists its fields and holds none that is secret.
10. Settings: nothing read from the environment outside the settings module; no secret, address or credential written into the code.
11. Tests: the change has a `test_*.py` that covers the normal path and at least one error path; no test leans on the state another one left.
12. Size (a note, never a reason to return the change by itself): a function far beyond 30 lines or a module far beyond 300.

## What counts as proof

- The four checks (`ruff check`, `ruff format --check`, `mypy`, `pytest`) are run again by whoever verifies, on the paths of the change, and the output is read: the number of files checked and of tests collected, not only the last line. A report that says they passed is not a run.
- A tool that is not configured is reported as "not configured". It is not a pass, and it is not installed in passing.
- An endpoint works when a real request to the running service returns the expected body, the expected status, and the row is in the database afterwards. Status 200 with an empty or wrong body is a failure.
- Each endpoint is called at least once the wrong way: invalid input (the validation status, 422 in FastAPI), a missing resource (404), a conflict (409) where one is possible, and a request without the right (401 or 403).
- A new or changed test passes when run alone (`uv run pytest <file>::<test>`) and in the full run.
- Async tests really ran: the count of passed tests grew by the number of tests added.
- `uv run pytest --cov` shows the new module executed, at least on the normal path. Coverage is evidence that code ran, not that it is right.

<!-- END: the lines for the reviewer and for the proof table -->
