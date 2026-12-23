#!/usr/bin/env python3
"""Decide who reviews Codex approval requests, from config values you supply.

Models the Codex CLI 0.180 rules listed in README.md. Reads no files.
"""
import argparse
import json

CHOICES = {
    "approvals_reviewer": ("unset", "user", "auto_review"),
    "approval_policy": ("on-request", "never", "granular"),
    "sandbox_mode": ("workspace-write", "read-only", "danger-full-access"),
    "provider": ("openai", "custom", "ollama"),
    "guardian_approval": ("on", "off"),
}

DEMO_DEFAULTS = {
    "approvals_reviewer": "unset",
    "approval_policy": "on-request",
    "sandbox_mode": "workspace-write",
    "provider": "openai",
    "guardian_approval": "on",
}

VERDICT_TEXT = {
    "auto_review": "auto_review reviews approval requests",
    "user": "You (user) review approval requests",
    "none": "Nobody reviews: no approval requests happen",
}


def decide(approvals_reviewer, approval_policy, sandbox_mode, provider,
           guardian_approval):
    """Return {"reviewer": "user" | "auto_review" | "none", "reasons": [...]}."""
    values = {
        "approvals_reviewer": approvals_reviewer,
        "approval_policy": approval_policy,
        "sandbox_mode": sandbox_mode,
        "provider": provider,
        "guardian_approval": guardian_approval,
    }
    for key, value in values.items():
        if value not in CHOICES[key]:
            raise ValueError(f"invalid {key}: {value!r}")

    if approval_policy == "never":
        return {"reviewer": "none", "reasons": [
            "approval_policy is never, so no approvals happen. "
            "The reviewer setting has no effect."]}

    if approvals_reviewer != "unset":
        return {"reviewer": approvals_reviewer, "reasons": [
            f"approvals_reviewer is explicitly {approvals_reviewer}. "
            "An explicit reviewer wins."]}

    conditions = [
        (provider == "openai",
         f"provider is {provider}",
         "needs the built-in OpenAI default endpoint"),
        (guardian_approval == "on",
         f"guardian_approval is {guardian_approval}",
         "needs on"),
        (approval_policy in ("on-request", "granular"),
         f"approval_policy is {approval_policy}",
         "needs on-request or granular"),
        (sandbox_mode == "workspace-write",
         f"sandbox_mode is {sandbox_mode}",
         "needs workspace-write"),
    ]
    reasons = ["approvals_reviewer is unset, so the default rules apply."]
    reasons += [f"{'PASS' if ok else 'FAIL'}: {found} ({need})."
                for ok, found, need in conditions]
    eligible = all(ok for ok, _, _ in conditions)
    reasons.append("All conditions pass, so the default is auto_review."
                   if eligible else
                   "At least one condition fails, so the reviewer falls back to user.")
    return {"reviewer": "auto_review" if eligible else "user", "reasons": reasons}


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Decide who reviews Codex approval requests (Codex CLI 0.180 "
                    "rules). Does not read your config. Omitted flags use demo values.")
    for key, choices in CHOICES.items():
        parser.add_argument("--" + key.replace("_", "-"), choices=choices,
                            help=f"demo value: {DEMO_DEFAULTS[key]}")
    parser.add_argument("--json", action="store_true", help="print JSON")
    args = vars(parser.parse_args(argv))

    inputs = {k: args[k] or DEMO_DEFAULTS[k] for k in CHOICES}
    assumed = [k for k in CHOICES if args[k] is None]
    result = decide(**inputs)

    if args["json"]:
        print(json.dumps({**result, "inputs": inputs, "assumed_demo_values": assumed},
                         indent=2))
        return 0

    print(f"Verdict: {VERDICT_TEXT[result['reviewer']]}")
    print("Inputs:")
    for key, value in inputs.items():
        print(f"  {key} = {value}" + ("  (demo value)" if key in assumed else ""))
    print("Reasons:")
    for reason in result["reasons"]:
        print(f"  - {reason}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
