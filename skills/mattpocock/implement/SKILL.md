---
name: implement
description: "Implement a piece of work based on a spec or set of tickets."
disable-model-invocation: true
---

Implement the work described by the user in the spec or tickets.

If the user passes a ticket reference, fetch it (and its spec, if any) from the issue tracker and state its title before starting. If the reference is ambiguous, ask.

Call the Skill tool with "tdd" where possible, at pre-agreed seams.

Run typechecking regularly, single test files regularly, and the full test suite once at the end.

Once done, commit your work to the current branch.

Then call the Skill tool with "code-review" to review all commits made in this session. Commit any fixes on top.

---

Portability fallback: if the client has no Skill tool, read the referenced skill directly at `../tdd/SKILL.md`, `../code-review/SKILL.md` and follow it.

---

All relative paths in this skill are relative to this file's real location: resolve symlinks first (realpath/readlink -f) before following `../`.
