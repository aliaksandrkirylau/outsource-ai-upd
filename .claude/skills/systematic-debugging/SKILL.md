---
name: systematic-debugging
description: Use for any bug, failing test, wrong or empty data, or unexpected behaviour, before proposing a fix. Especially for silent failures such as a success response with wrong or empty data, a redirect loop, or a page that stays blank.
user-invocable: false
---

# Systematic debugging

**Rule:** no fix without the root cause. A symptom fix is a failure.

## Known traps of this project

Check `product/CLAUDE.md` §Known traps first: it lists the traps that have already bitten on this stack. Add a trap there when a new one bites (one line: the symptom, the real cause, how to check).

Typical families worth a first look in a web product:
- Sign-in: a wrong redirect address or scheme behind a proxy, a session cookie that is not sent (SameSite, Secure on http), clock skew on token validation.
- Sessions and CSRF between a separate frontend and the backend: cookie domain, trusted origins, credentials mode of the request.
- Embedded content: frame and content security headers on either side, sandbox flags, third-party cookies.
- Signed links and tokens: an expiry shorter than the page load, clock differences, URL-encoding of the signature.
- Permissions: a check present in the page but missing in the API behind it.

## Phase 1: root cause

1. Read the full error and the actual response, not the code.
2. Reproduce reliably with known test data. Capture the exact input and output. Not reproducible: gather more data, do not guess.
3. Check the data directly when a result is empty or wrong: does the row, the grant, the user exist? Count with and without the filter.
4. Check what changed recently around the failing area: `git log` and `git diff` of the path, dependency versions, configuration.
5. Follow the request across boundaries (browser, frontend, backend handler, permission check, database, external service) and find where it goes wrong. Investigate only that layer.

## Phase 2: compare

Find a working example of the same kind in the code and list every difference.

## Phase 3: one hypothesis

State it: "X is the cause because Y." Test it with the smallest possible step, preferably outside the code (a shell query, a single request, a header check). Wrong: form a new hypothesis; never stack changes.

## Phase 4: fix

1. A rerunnable reproduction first: a failing test or the exact request with its wrong output.
2. One fix at the root cause. No bundled improvements. No fallback that makes an empty result look full.
3. Verify with `verification-before-completion`: the reproduction, then the neighbours.
4. Three failed fixes: stop and question the design; report it instead of trying a fourth.

## Scope

Root-cause work surfaces other issues. Fix only the in-scope cause; report the rest as findings.
