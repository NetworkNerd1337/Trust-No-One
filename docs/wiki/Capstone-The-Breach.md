# Capstone — The breach

It is the morning of the access review, and the portal is
wide open in five places at once: a leaked token, an
over-privileged service account, and a secret in the git
history. Find the holes, revoke, rotate, restore.

## The scenario

Last night a build log was pasted into a public channel,
and it was not just a build log. It had a token in it —
and by the time anyone noticed, the same token had been
used to call the admin endpoints, and the service
account's client secret was being used from a laptop that
is not the sync server. The access review is today. Fix
the portal before it starts.

Five things are wrong, one from each of the earlier labs:

1. **Expired tokens are accepted** — the expiry is never
   verified.
2. **Alice can open the admin pages** — the role check is
   gone.
3. **The database password is hardcoded in the code** —
   rotating it in Vault changes nothing.
4. **Any user token can call the machine endpoints** —
   the service check is gone.
5. **Logout revokes nothing** — the old tokens keep
   working after logout.

## Break it

```bash
python capstone/break_it.py
```

## What to do

You have seen all five of these before, in isolation.
This time they are stacked, and the investigation is the
job. The questions to answer, in order:

1. **What is the leaked token, and is it still alive?**
   Check the expiry. If the expiry check is gone, an old
   token is still a key.
2. **What can the leaked token reach?** Try the admin
   pages with it. If Alice's token opens them, the role
   check is gone.
3. **What password is the portal actually using?** Rotate
   it in Vault and see whether the portal notices. If it
   does not, the password is hardcoded somewhere.
4. **Can a person call a machine endpoint?** Try the sync
   endpoint with a user token. If it answers, the service
   check is gone.
5. **Does logout end the session?** Log out, then use the
   old tokens. If they still work, the revocation is gone.

## The response, in order

Fixing the code is half the job. The other half is the
incident response:

1. **Revoke.** Log every affected token out — revoke the
   refresh tokens and end the sessions in Keycloak, and
   put the access tokens' ids on the revocation list.
2. **Rotate.** Rotate the service client secret in
   Keycloak, and rotate the database password in Vault —
   and only then check that the portal picks up the new
   value. The old secret in the git history is dead the
   moment the rotation lands, and it stays dead because
   the code no longer contains a secret to leak.
3. **Restore.** Bring the five checks back, and prove
   each one with the verify script.

## Check your work

```bash
python capstone/verify.py
```

All nine checks green means the portal is fixed and the
breach is closed. If you get stuck,
`python capstone/fix_it.py` applies all five fixes for
you — but do it by hand first. The incident response
above is the part the fix script cannot do for you.

Next: [The Portal](The-Portal)
