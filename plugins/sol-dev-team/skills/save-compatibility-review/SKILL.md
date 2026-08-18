---
name: save-compatibility-review
description: Internal Sol Dev Team review guidance for save and persisted-state changes. Use whenever serialization changes require versioning, migration, stable IDs, defaults, damaged-data handling, or restoration.
---

# Save compatibility review

Check schema version, backward compatibility, migrations, defaults for missing fields, unknown fields, stable identifiers, atomic writes, partial or damaged data, removed content, and restoration of in-progress simulation state.

Treat silent data loss and failure to load existing saves as blocking. Require explicit evidence or mark the compatibility check as not performed.
