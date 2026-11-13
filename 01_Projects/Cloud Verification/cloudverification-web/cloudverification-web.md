---
created: 2026-11-13
status: active
tags: [cloud-verification, cloudverification-web, web]
---

# cloudverification-web

The customer-facing web portal of [[Cloud Verification]], used by customer companies. Not documented yet: no notes have been written from this repo.

Related: [[Cloud Verification]] · [[cloudverification-api]] · [[cloudverification-admin]]

**Repository**: https://github.com/greenstem-web/cloudverification-web
**Local folder**: `../Cloud Verification/cloudverification-web`, relative to the vault (not in git)

## Known from the API side

From [[cloudverification-api]], not from this repo's code:

- Logs in through `POST /api/website/auth/login` and receives a token with role `Company`.
- Production address allowed by the API's CORS policy: `https://cloudverification-web.greenstem.com.my`.

## Next Actions

- [ ] Write the cloudverification-web notes from its source
