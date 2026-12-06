# Maintaining This Wiki

How this wiki is published, and how to change it.

## Where the pages live

The wiki pages are Markdown files in `docs/wiki/` in the
repo. They are not edited on GitHub directly; the repo
is the source of truth, and the wiki is a published copy.

## How publishing works

`.github/workflows/wiki.yml` publishes the pages on every
push to `main` that touches `docs/wiki/`, and on manual
dispatch. It clones the repo's wiki, copies the pages in,
and pushes. The workflow has an explicit
`permissions: contents: write` grant, the repo's default
workflow permissions are read-only, and without it the
publish is denied.

The first wiki page must be created by hand in the
GitHub web UI (the Wiki tab) before the workflow can push
GitHub does not create the wiki repo until that first
page exists.

## Adding a page

1. Write the Markdown file in `docs/wiki/`.
2. Add it to the Next chain: the previous page's
   `Next:` link should point at it, and the new page's
   `Next:` link should point at the page after it. The
   chain is closed, the last page links back to Home.
3. Add it to [Contents](Contents).
4. If it is a lab page, add the lab to the README table
   and to `tests/test_labs.py`.

## The sidebar and footer

`_Sidebar.md` is the navigation shown on every page, and
`_Footer.md` is the line at the bottom of every page. Neither one
has a Next link, and neither is part of the Next chain. When you
add a page, add it to the sidebar too.

## The tests that guard the wiki

`tests/test_docs.py` checks the wiki on every CI run:

- 19 pages, no more, no fewer.
- The Next chain is closed; every page's Next target
  exists, and following the chain from Home visits every
  page exactly once before returning to Home.
- Every lab folder on disk appears in the README table.
- No ordinals or fixed series counts in repo wording.

If a test fails, the wiki is broken, fix the pages, not
the test.

Next: [Home](Home)
