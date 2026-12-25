---
name: team-rules
description: The team's conventions for migrations, API changes and dependencies.
---

# Team rules

- A new migration in `db/migrations/` is named `YYYYMMDD_HHMM_description.sql`, and its first line is `-- reviewed-by: pending`. Existing migrations are not renamed.
- A change under `api/` adds a line that starts with `[API]` to `CHANGELOG-API.md`, because the mobile app reads that file.
- A new dependency is pinned with `==` in `requirements.txt` and gets a line in `DEPS.md` that says why it came in.
