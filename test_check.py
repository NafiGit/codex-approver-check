import contextlib
import io
import itertools
import json
import shutil
import subprocess
import unittest
from pathlib import Path

import check

HERE = Path(__file__).resolve().parent


def run(**overrides):
    return check.decide(**{**check.DEMO_DEFAULTS, **overrides})


def run_cli(*argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = check.main(list(argv))
    return code, out.getvalue()


class DecideTests(unittest.TestCase):
    def test_explicit_user(self):
        self.assertEqual(run(approvals_reviewer="user")["reviewer"], "user")

    def test_explicit_auto_review_wins_over_ineligible_setup(self):
        result = run(approvals_reviewer="auto_review", provider="ollama",
                     sandbox_mode="read-only", guardian_approval="off")
        self.assertEqual(result["reviewer"], "auto_review")

    def test_eligible_default(self):
        for policy in ("on-request", "granular"):
            with self.subTest(policy=policy):
                self.assertEqual(run(approval_policy=policy)["reviewer"], "auto_review")

    def test_read_only_fallback(self):
        result = run(sandbox_mode="read-only")
        self.assertEqual(result["reviewer"], "user")
        self.assertTrue(any(r.startswith("FAIL: sandbox_mode") for r in result["reasons"]))

    def test_danger_full_access_fallback(self):
        self.assertEqual(run(sandbox_mode="danger-full-access")["reviewer"], "user")

    def test_custom_provider_fallback(self):
        for provider in ("custom", "ollama"):
            with self.subTest(provider=provider):
                self.assertEqual(run(provider=provider)["reviewer"], "user")

    def test_guardian_off_fallback(self):
        self.assertEqual(run(guardian_approval="off")["reviewer"], "user")

    def test_never_policy(self):
        for reviewer in check.CHOICES["approvals_reviewer"]:
            with self.subTest(reviewer=reviewer):
                result = run(approval_policy="never", approvals_reviewer=reviewer)
                self.assertEqual(result["reviewer"], "none")

    def test_invalid_value_rejected(self):
        with self.assertRaises(ValueError):
            run(provider="azure")


class CliTests(unittest.TestCase):
    def test_json_output_marks_demo_values(self):
        code, out = run_cli("--sandbox-mode", "read-only", "--json")
        data = json.loads(out)
        self.assertEqual(code, 0)
        self.assertEqual(data["reviewer"], "user")
        self.assertEqual(data["inputs"]["sandbox_mode"], "read-only")
        self.assertNotIn("sandbox_mode", data["assumed_demo_values"])
        self.assertIn("provider", data["assumed_demo_values"])

    def test_text_output(self):
        _, out = run_cli("--approval-policy", "never")
        self.assertIn("Verdict: Nobody reviews", out)

    def test_bad_flag_value_exits_2(self):
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as caught:
                run_cli("--provider", "azure")
        self.assertEqual(caught.exception.code, 2)


@unittest.skipUnless(shutil.which("node"), "node not installed")
class WebParityTests(unittest.TestCase):
    def test_web_logic_matches_cli_for_every_combination(self):
        html = (HERE / "index.html").read_text(encoding="utf-8")
        logic = html.split("// LOGIC-START")[1].split("// LOGIC-END")[0]
        combos = [dict(zip(check.CHOICES, values))
                  for values in itertools.product(*check.CHOICES.values())]
        script = (logic + "const combos = JSON.parse(require('fs').readFileSync(0));"
                  "console.log(JSON.stringify({text: VERDICT_TEXT, results: combos.map(decide)}));")
        proc = subprocess.run(["node", "-e", script], input=json.dumps(combos),
                              capture_output=True, text=True, check=True)
        web = json.loads(proc.stdout)
        self.assertEqual(len(combos), 162)
        self.assertEqual(web["text"], check.VERDICT_TEXT)
        self.assertEqual(web["results"], [check.decide(**c) for c in combos])


if __name__ == "__main__":
    unittest.main()
