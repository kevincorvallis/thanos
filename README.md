# Thanos

Get independent Claude and Gemini perspectives before committing to a design.

Thanos sends the same brief to both models through Cursor, keeps their original responses, and optionally asks Claude to reconcile their findings. Use it for UI critique, planning, architecture, adversarial analysis, or code review. You get a review to investigate, with the disagreements and evidence intact.

This is a local command-line tool and an optional assistant skill. It is not a hosted service or a Mac App Store application.

## What you need

- macOS and Python 3.9 or later. The release has been tested on macOS; native Windows is not supported.
- [Cursor CLI](https://cursor.com/docs/cli/installation), installed separately from the Cursor desktop app, with an authenticated account and access to the requested models.
- A local execution tool if you want an assistant to run the skill. Loading instructions into a cloud-only chat does not connect it to your computer.

Follow Cursor's installation instructions, then use its [browser login](https://cursor.com/docs/cli/reference/authentication):

```sh
agent login
agent status
```

Thanos uses your own Cursor account. Review calls count toward its usage and may incur charges under your plan. Check [Cursor's current pricing](https://cursor.com/pricing) and your account limits before running large briefs. A normal run makes two independent review calls and one reconciliation call; `--no-reconcile` makes two. Thanos does not estimate or cap currency spend.

## Install

### Homebrew

```sh
brew install kevincorvallis/tap/thanos-review
cross-review --help
```

Homebrew installs the command and Python. Install Cursor CLI separately, then log in as described above. Homebrew does not call models or change your assistant settings.

Homebrew stores the optional assistant skill at `$(brew --prefix thanos-review)/share/thanos/skills/thanos`. Follow the tap's [skill setup instructions](https://github.com/kevincorvallis/homebrew-tap#optional-thanos-skill) to add it to Codex. Keep any existing skill changes before replacing a manual installation.

### Download or source

Download `thanos-0.1.0.zip` from [Releases](https://github.com/kevincorvallis/thanos/releases/latest), extract it, open the extracted folder in Terminal, and run:

```sh
python3 install.py
```

Or clone the source:

```sh
git clone https://github.com/kevincorvallis/thanos.git
cd thanos
python3 install.py
```

The installer copies `bin/cross-review` to `~/bin/cross-review` and the skill to `${CODEX_HOME:-~/.codex}/skills/thanos/`. It does not install Cursor, log in, edit shell settings, or call any models. It preserves unrelated files and refuses to overwrite different files unless you pass `--replace`. Replaced files are backed up under `~/.local/state/thanos/backups/`.

Open a new assistant session after installing. In Codex, invoke `$thanos`, followed by your request:

```text
$thanos Review this settings flow for usability, accessibility, and confusing states.
```

In a desktop ChatGPT environment that exposes local skills and execution, select `@thanos` when it is available. Otherwise, run the command-line tool directly or provide its reports to your assistant.

## Run a review

Write a self-contained UTF-8 brief outside the repository. Include the goal, constraints, relevant code or design, and actual test evidence. File paths and URLs alone are not enough: reviewers cannot open them.

With Homebrew, use `cross-review`. For a manual installation, use `~/bin/cross-review` in the examples below.

```sh
cross-review models
cross-review run /path/to/private/brief.md --mode design
```

| Mode | Use it for |
| --- | --- |
| `ui` | Flows, interaction states, accessibility, and copy |
| `planning` | Approaches, sequencing, dependencies, and acceptance checks |
| `design` | Architecture, interfaces, invariants, and tradeoffs |
| `adversarial` | Counterexamples, failure cases, and recovery gaps |
| `code` | A bounded diff or implementation with surrounding contracts |

The defaults are Claude Opus 5.5 (`claude-opus-5-5-medium`) and Gemini 4 Argon (`gemini-4-argon-high`). Your live Cursor catalogue determines availability. Thanos stops if an exact model is unavailable; it does not silently choose another. To select available alternatives, supply exact IDs:

```sh
cross-review run /path/to/private/brief.md --mode planning \
  --claude-model EXACT_CLAUDE_ID --gemini-model EXACT_GEMINI_ID
```

Useful options:

- `--dry-run`: validate the brief and live catalogue without invoking reviewers. Cursor still runs and may contact its service.
- `--no-reconcile`: keep only the two independent reviews.
- `--output DIR`: use a new or empty output directory.
- `--timeout SECONDS`: set the timeout for each review call; default 600.
- `CROSS_REVIEW_CURSOR=/path/to/executable`: select a specific Cursor CLI executable.

## Read the result

The command prints its private output directory, normally `~/.local/state/cross-review/<run>/`. It contains the frozen brief, prompts, model catalogue, independent responses, event streams, and completion metadata. A completed reconciliation also produces `report.md`.

Check `manifest.json` and each reviewer's `metadata.json`, especially after a failure. A timeout or malformed response can leave useful partial results, but it is not a completed review. Requested model IDs and Cursor-reported runtime labels are recorded separately; those labels are not independent verification of the provider's backend.

Model agreement is not evidence that an implementation works. Verify findings against the source and run focused tests before acting on them.

## Privacy and limits

Only the text you put in the brief is intentionally submitted. UI reviews receive written observations or DOM/accessibility excerpts, **not screenshot pixels**. The reviewers cannot inspect the working repository, follow links, or run tests through this workflow.

Each reviewer runs in a separate temporary workspace with Cursor ask mode, sandboxing, and project-level tool denials. Thanos rejects tool activity in review events. These controls do not certify complete process isolation: Cursor startup and account-level configuration may still apply. The CLI uses its normal authentication; Thanos does not bundle or copy credentials.

The brief and outputs are stored locally with owner-only permissions, but review text is sent through Cursor to the selected models. Include only material you are authorized to share, omit secrets, and review Cursor's applicable data-handling settings. Local artifacts are retained until you remove them. Do not commit them to a public repository.

## Update or uninstall

For a Homebrew installation:

```sh
brew upgrade kevincorvallis/tap/thanos-review
# To remove the command:
brew uninstall kevincorvallis/tap/thanos-review
```

An optional skill copied into Codex stays there until you remove or update it.

From a newer release folder, run `python3 install.py --replace`. The installer backs up changed files before replacing them. Keep any customizations you want to merge later.

From the release folder matching your installed version:

```sh
python3 install.py --uninstall
```

Uninstall removes only package files whose contents still match that release. Modified files, other skills, Cursor, credentials, backups, and review artifacts remain. If a file was changed, the installer reports it for manual review.

## Development

The runner uses Python's standard library. The automated tests use a fake Cursor executable and do not make model calls:

```sh
python3 -B -m unittest discover -s tests -v
python3 scripts/package.py --output dist
```

The package builder uses an explicit file list, excludes local reports and credentials, and emits a ZIP plus a SHA-256 checksum. See [NOTICE.md](NOTICE.md) for source provenance and the preserved [MIT license](LICENSE-MIT.txt).

Thanos is an independent project and is not affiliated with Cursor, Anthropic, Google, or OpenAI.
