---
created: 2026-11-13
status: active
tags: [cloud-verification, cloudverification-admin, web]
---

# cloudverification-admin

The admin web app of [[Cloud Verification]], used by Greenstem staff. Not documented yet: no notes have been written from this repo.

Related: [[Cloud Verification]] · [[cloudverification-api]] · [[cloudverification-web]]

**Repository**: https://github.com/greenstem-web/cloudverification-admin
**Local folder**: `../Cloud Verification/cloudverification-admin`, relative to the vault (not in git)

## Known from the API side

From [[cloudverification-api]], not from this repo's code:

- Logs in through `POST /api/staff/auth/login` and receives a token with role `Admin`.
- Production address allowed by the API's CORS policy: `https://cloudverification-admin.greenstem.com.my`.
- Receives a push when a new device is waiting for approval.

## Next Actions

- [ ] Write the cloudverification-admin notes from its source
