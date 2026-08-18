---
name: save-compatibility-review
description: Internal Multi-Model Dev Team skill. Use only inside an explicitly activated Multi-Model Dev Team workflow. Review gameplay state and save changes for versioning, migration, stable IDs, defaults, damaged data, and restoration. Use whenever persisted state or serialization changes.
---

# Save compatibility review

Check schema version, backward compatibility, migrations, defaults for missing fields, unknown fields, stable identifiers, atomic writes, partial or damaged data, removed content, and restoration of in-progress simulation state.

Treat silent data loss and failure to load existing saves as blocking. Require explicit evidence or mark the compatibility check as not performed.
