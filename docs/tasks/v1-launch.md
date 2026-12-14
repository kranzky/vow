# Launch Vow 1.0.0

Jason's decision on 14 December 2026 is to launch Vow as a usable product,
then pause development indefinitely. Someone arriving during the pause should
be able to understand its guarantees, install the tools, run an example and
report a bug without needing a maintainer.

Use [ROADMAP.md](../../ROADMAP.md) to track the six steps below. Tick each item
only after checking its outcome. Aim for one or two days of preparation.
Freeze feature work and fix release blockers. The 1.0 launch and indefinite
pause supersede the alternative release paths in the December review.

Start with `git status -sb`, `git log --oneline origin/main..HEAD`, the
[unreleased changes](../../CHANGELOG.md) and the actual tag and release state.
At handoff the last release was v0.9.12 and local `main` included an unpushed
Z3 resource-limit fix (`f4fc57a`). Preserve that fix or its equivalent. Resume
any work already in progress without duplicating a tag, PR or release.

## L01. Define what 1.0 promises

Freeze the current language, C backend and bundled library in
[the specification](../SPEC.md). Document 1.x source compatibility, what
happens when a soundness fix rejects previously accepted code, and which
details can change, such as diagnostics, generated C and proof cache keys.
Keep the frozen v0.3 Rust compiler in the differential tests. Identify the
tested Z3 version and supported platforms. Give no timetable for future releases.

Explain what verification covers. Reviewers still need to check whether
contracts express the intended behaviour. A proof applies when execution
reaches the relevant point. Overflow can trap, termination needs measures,
and external C effects are trusted. Check claims against [SOUNDNESS.md](../SOUNDNESS.md).

## L02. Report the evidence

Publish a short, dated follow-up alongside the [agent results](../../bench/agent/RESULTS.md)
and link it from the comparison page. Preserve the original submissions, logs
and 100 cases. Keep execution speed, finished source size and agent effort separate.

- Both submissions passed all 100 cases. The single Vow session used 183,000
  tokens and 16 minutes versus 66,000 and 4 minutes for Python. The [Vow author](../../bench/agent/runs/2026-12-02-dry-run/vow/NOTES.md)
  also wrote a Python oracle and ran about 11,500 comparisons. The trial
  establishes feasibility. It cannot establish a general productivity advantage.
- A 14 December review at `f4fc57a` counted 7,342 source tokens for the saved
  Vow file, 5,271 for a rewrite using current features and 3,564 for Python
  (`o200k_base`, comments included). The reviewer knew the solution. Treat the
  rewrite as a size observation only. If available, preserve the local review
  in `build/agent-review-f4fc57a/` before cleaning. It is ignored by Git.
  Only present reproducible figures as new benchmark results.

Record the two cases below separately. Use copies of the saved [tally.vow](../../bench/agent/runs/2026-12-02-dry-run/vow/tally.vow)
in a temporary directory. Both checks work without the local review files.
Run `python3 bench/agent/tally/run_tests.py bench/agent/tally/tests/full PATH_TO_BINARY`
on each build. Compare `balance FILE --format csv` with the [reference](../../bench/agent/tally/reference/tally.py).

**Minimum integer.** Generate 92,233 transactions dated `2026-01-01` with
a posting to `a` of `-999999999999.99` and one more with `-720368548680.41`.
In each transaction add a second posting with no amount, alternating accounts
`c` and `b` starting with `c`. Account `a` reaches exactly −2⁶³ cents. The
original formatter panics with exit 101. In a copy, import `decimal` from
`std/text.vow` and replace the body of `fmt_amount` with
`return decimal(n: c, places: 2)`. The expected amount is `-92233720368547758.08`.

**Missing first amount.** In a separate copy change the balance branch's
`if i == missing then` to `if (missing >= 0) and (i == (len(posts) - 1)) then`.
This deliberate mistake passes all 100 cases. This input should total zero
and instead gives `-1.00`.

```text
2026-01-01
  a
  b 1.00
```

Immediately after that `end if`, add
`assert (i == missing) implies ((total + amt) == 0)`. It verifies on the
original and blocks the faulty change. An inconclusive proof blocks the
build too. Only report a counterexample if the solver supplies one.

## L03. Prepare the product

- Give [README.md](../../README.md) and `site/home.html` a clear introduction,
  supported platforms, prerequisites, installation and a copyable first program.
  Show a successful check and a useful failure. Explain when to choose Vow.
- Reconcile `docs/COMPARISON.md`, both Vow guides, `docs/STDLIB.md` and
  `site/llms.txt`. Check stale v0 language, module support and counts, the
  6,000-line compiler claim and statements about reviewing only signatures.
  Edit site sources and `site/pages.txt` as needed. `public/` is generated.
- Set `vow_version()` in `compiler/vowc.vow` to `1.0.0`. Prepare a dated
  changelog and release notes covering the changes since v0.9.12, including
  the solver safeguards. Regenerate the seed through the bootstrap target.
  The [site workflow](../../.github/workflows/site.yml) deploys after successful
  main CI, so keep installation links valid before the new downloads exist.

## L04. Verify the candidate and obtain review

Use a C compiler, Rust for the frozen bootstrap, Python 3 and pinned Z3.
Install the solver with `tools/install-z3.sh` if needed. From the repository root run

```sh
export VOW_Z3="$PWD/build/z3/z3"
make bootstrap
make test
make fuzz-gen COUNT=100
make site
build/vowc version
build/vowc run examples/bsearch.vow --no-cache
```

Check the version, generated site and links. Include the refreshed seed in the
candidate. From a clean checkout of the candidate, repeat the bootstrap and
confirm `git diff --exit-code -- seed/vowc.c`. Investigate failures before publishing.

For each PR, give Jason the Linear review link when available, candidate
commit and clickable absolute local path to `build/vowc`. Monitor both macOS
and Linux [CI](../../.github/workflows/ci.yml). Once all required builds and
tests have passed, tell Jason they passed and the PR is ready to merge. Jason
reviews and merges. During an authorized launch, keep him informed and keep
checking for the merge. Then verify the merged commit's CI and site deployment
before releasing.

## L05. Publish the release

Within Jason's release authorization, tag the tested main commit `v1.0.0`,
push the tag, create a **draft** release with the notes and dispatch
[Release](../../.github/workflows/release.yml) with input `tag=v1.0.0`.
**Dispatch can publish the release.** The workflow tests and uploads the
compiler and language server for macOS universal, Linux x86-64 and Linux
arm64, then publishes the draft as latest. Monitor all jobs. Check all three
archives and their SHA-256 files. Update and test the separate
`kranzky/homebrew-vow` formula against the published source and checksum.

## L06. Verify the public product and pause

Verify the public tag, latest release, live [website](https://vow.kranzky.com),
documentation and download links. Test the site's `install.sh` with a fresh
temporary `VOW_INSTALL_DIR` and the default latest version. Check the installed
`vowc version`, run the example and confirm `vow-lsp` works. Check the Homebrew
installation independently. Report any unverified platform or blocked channel.

Record the release date, commit, links and checks in the roadmap and the
launch in `project.json`. Keep its product status `launched`. Update public
status text to say development is paused indefinitely. Verify the resulting
site deployment. Give Jason the release links and verification results.

Leave the repository unarchived, issues open, and the site, CI, downloads,
installer and tap available. Make no support or response-time commitment.
Stop here. Further development, including any new agent trials, waits for
Jason to resume it. The review suggested a possible reason to revisit the
decision later. Look for repeatable savings of at least 20% per accepted change
at equal quality, or fewer consequential defects at comparable cost. Count
specification, retries and human review as well as generation.
