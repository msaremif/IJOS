# Provenance

Where this repository comes from, and what its history leaves out.

## Source

IJOS was developed in a private repository. Its accepted state of December 23, 2026
(version 0.6.0, commit `656040aee5f9d7b54f6ec116e4efd487e0b9563f` of that repository) is the
source of version 0.7.0. The private repository and its complete history are preserved. They
are not published and not needed to use IJOS.

**No commit of that repository is in this one.** This history was begun anew, so that
nothing which was once written there can be read here. Commit IDs of the two repositories
are unrelated.

## What was left out

By category, without the content:

- names and case facts from real investigations, which stood in checks and design records;
- one editor's personal editorial profile and correction register;
- design records, proposals and implementation records written for the original author;
- empty placeholder folders and a binary copy of a tool whose source is included.

## What was changed for distribution

The rules of the three Skills and the product profiles were kept. Changed were: passages
that named one person's preferences, one platform or one computer; the version rule, which
now begins with this history; and the checks that tested the removed material, which now
use invented names. `CHANGELOG.md` lists the additions of 0.7.0.

## Names used in the checks

The conformance suite looks for names that must not appear here. A list of real names would
be a leak in itself, so the suite holds only invented ones. A maintainer keeps the real list
in a private file and names it in the environment variable `IJOS_PRIVATE_TERMS` when running
the suite before a release.
