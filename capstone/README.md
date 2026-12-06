# Capstone — The breach

Everything at once: a leaked token, an over-privileged
service account, and a secret in git history — on the
morning of the quarterly access review.

## Goal

Find all five holes, close them, and get the portal
through the review.

## The morning

It is the morning of the quarterly access review, and the
security engineer found three things before coffee:

1. **A token in a log file.** An access token was pasted
   into a support ticket on Friday. It expired on
   Saturday — or it should have. The portal is still
   accepting it.
2. **A service account doing admin work.** The sync
   job's token was used to open the admin dashboard. The
   sync job is a machine; it has no business on an admin
   page. And Alice's token opened the sync endpoint too —
   the doors are open in both directions.
3. **A password in git history.** The database password
   is in the code, and it has been there since the first
   commit. Deleting the line will not delete it from
   history — and nobody rotated it.

And two more, once you start looking:

4. **The logout that does nothing.** Alice logged out on
   Friday and her tokens still work.
5. **The secret that never rotated.** Vault has a new
   database password. The portal is still using the old
   one.

Your job: find each one, fix it, and prove the portal
holds. Five bugs, one from each of Labs 02, 03, 04, 05,
and 06:

1. **Expired tokens are accepted.** The expiry is never
   checked.
2. **Any logged-in user is an admin.** The role check is
   gone.
3. **The database password is hardcoded.** Vault is
   never read.
4. **Any logged-in user can call a machine endpoint.**
   The service check is gone.
5. **Logout revokes nothing.** The tokens keep working.

## Break it

```bash
python capstone/break_it.py
```

## Fix it

Work through the labs in order — Lab 02, Lab 03, Lab 04,
Lab 05, Lab 06 — and fix each bug the way its lab
teaches. The fastest way to find them is to run the
verify script and read what fails: each failing check
names the bug.

## Check your work

```bash
python capstone/verify.py
```

Nine checks: an expired token refused, Alice refused the
admin pages, Bob admitted, the rotated secret showing up,
Alice refused the sync endpoint, the service token
admitted, and a logout that actually kills both tokens.
If you get stuck, `python capstone/fix_it.py` applies all
five fixes — try it by hand first.
