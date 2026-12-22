---
name: grill-with-docs
description: A relentless interview to sharpen a plan or design, which also creates docs (ADR's and glossary) as we go.
disable-model-invocation: true
---

Call the Skill tool twice, for "grilling" and "domain-modeling".

---

Portability fallback: if the client has no Skill tool, read the referenced skill directly at `../grilling/SKILL.md`, `../domain-modeling/SKILL.md` and follow it.

---

All relative paths in this skill are relative to this file's real location: resolve symlinks first (realpath/readlink -f) before following `../`.
