## Matt additions (Aether_Forge overlay)
- Goal is ambiguous and a wrong direction is costly -> `../../mattpocock/grill-with-docs/SKILL.md` before picking a playbook.
- Facts that live outside the repo (papers, vendor or API docs) -> `research`.
- Existing code about to change heavily -> `improve-codebase-architecture` first.
- Work to split across agents or sessions -> `to-spec`, then `to-tickets`.
- New behavior inside the Feature playbook -> `tdd` (vertical red-green slices). Bugs keep `tdd-bugfix`.
- Before the Opening a PR playbook -> `code-review`, Spec axis against the originating spec or ticket, on top of the existing checks.
- Repo has a `verify-<app>` skill -> Prove It Works means running it and pasting its raw output.
- While this mode is active, its playbooks win over any other skill's process.
