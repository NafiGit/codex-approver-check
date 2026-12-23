# codex-approver-check

## The problem

Codex CLI can send an approval request to you or to an automatic reviewer (`auto_review`). If you leave `approvals_reviewer` unset, the answer depends on four other settings. Changing the sandbox or the model provider can move review from the automatic reviewer back to you, or the other way, without you editing `approvals_reviewer` at all.

This tool takes the values you give it and tells you who reviews, and which condition decided it. It models Codex CLI 0.180 rules. It needs Python 3 and has no other dependencies.

## Command line

```sh
python3 check.py --sandbox-mode read-only
```

```
Verdict: You (user) review approval requests
Inputs:
  approvals_reviewer = unset  (demo value)
  approval_policy = on-request  (demo value)
  sandbox_mode = read-only
  provider = openai  (demo value)
  guardian_approval = on  (demo value)
Reasons:
  - approvals_reviewer is unset, so the default rules apply.
  - PASS: provider is openai (needs the built-in OpenAI default endpoint).
  - PASS: guardian_approval is on (needs on).
  - PASS: approval_policy is on-request (needs on-request or granular).
  - FAIL: sandbox_mode is read-only (needs workspace-write).
  - At least one condition fails, so the reviewer falls back to user.
```

| Flag | Values | Demo value if omitted |
| --- | --- | --- |
| `--approvals-reviewer` | `unset`, `user`, `auto_review` | `unset` |
| `--approval-policy` | `on-request`, `never`, `granular` | `on-request` |
| `--sandbox-mode` | `workspace-write`, `read-only`, `danger-full-access` | `workspace-write` |
| `--provider` | `openai`, `custom`, `ollama` | `openai` |
| `--guardian-approval` | `on`, `off` | `on` |
| `--json` | print JSON | |

Demo values are placeholders for trying the tool. Pass all five flags to describe your own setup.

With `--json`, the output has `reviewer` (`user`, `auto_review` or `none`), `reasons`, `inputs` and `assumed_demo_values`. The exit code is 0 for any verdict and 2 for an invalid flag value.

## Screenshots

![Checker showing auto_review verdict with demo defaults](screenshots/checker-auto-review.png)

Demo defaults only. The eligible setup defaults to auto_review.

![Checker showing user review verdict for a read-only sandbox](screenshots/checker-user-review.png)

Demo values only. A read-only sandbox falls back to user review.

## Web page

Open `index.html` in a browser. No server or network is needed. Pick the values and the verdict and reasons update as you change them. The page also shows the matching `check.py` command.

## Rules

Checked top to bottom. The first matching row decides.

| Order | Condition | Reviewer |
| --- | --- | --- |
| 1 | `approval_policy` is `never` | none, no approvals happen |
| 2 | `approvals_reviewer` is `user` or `auto_review` | the value you set |
| 3 | all of: provider is the built-in OpenAI default endpoint, `guardian_approval` is on, `approval_policy` is `on-request` or `granular`, `sandbox_mode` is `workspace-write` | `auto_review` |
| 4 | anything else | `user` |

## Limits

- It does not read your real config, profiles, environment or command line overrides. You supply every value.
- Managed or organisation policy can override your settings, and this tool cannot see it.
- `provider = openai` means the built-in provider on its default endpoint. If you point it at another base URL, choose `custom`.
- The rules are written into the code for Codex CLI 0.180. They were checked against the 0.180 release notes and approval documentation on 23 December 2026, not against a 0.180 binary. Other versions may behave differently, so check your version with `codex --version` and read its release notes.
- With `granular` approval policy, individual categories can be turned off. This tool does not model them.
- It says who reviews a request, not whether the request will be approved.

## Tests

```sh
python3 -m unittest -v
```

If `node` is installed, the tests also run the JavaScript from `index.html` on all 162 input combinations and compare it with `check.py`. Without `node` that test is skipped.
