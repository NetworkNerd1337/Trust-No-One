# Contributing

Contributions are welcome. This repo is a teaching
project: clarity matters more than cleverness, and every
change should be explainable to a learner who has never
seen Keycloak or Vault before.

## The rules

- **Keep the repo self contained.** A learner should be able to
  start here without having done any other lab repo, so do not
  write wording that assumes one.
- **Labs stay functional.** A lab is a thing a learner
  runs against the real stack, not a page to read. If a
  change does not change what a learner does, it probably
  belongs in the wiki, not a lab.
- **Demo credentials only.** Every credential in this repo
  is a throwaway demo value, labelled as such. Never
  commit a real secret, a real token, or a real password.
- **Pin versions.** Every pinned version must exist before
  it is written in, check the tag or the release first.

## How to propose a change

1. Fork the repo and open a branch.
2. Make the change, and run the tests:
   `python -m pytest tests/ -q`.
3. If the change touches a lab, run that lab's drill by
   hand: break, verify fails, fix, verify passes.
4. Open a pull request describing what a learner will
   notice differently.

## How to add a lab

A lab is a folder under `labs/` with a README, a
`break_it.py`, a `fix_it.py`, and a `verify.py`. Copy an
existing lab's structure. Lab 03 is the smallest
complete example. Add the lab to the README table, the
wiki (Home and a new page in `docs/wiki/`), and the lab
list in `tests/test_labs.py`.

Next: [Roadmap](Roadmap)
