"""Unit tests for the helper scripts. Run: python3 -m unittest discover -s tests"""
import io
import json
import os
import sys
import unittest
from contextlib import redirect_stdout

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))

import cidr_check  # noqa: E402
import cost_breakdown  # noqa: E402
import plan_risk  # noqa: E402
import readonly_guard  # noqa: E402

FIX = os.path.join(HERE, "fixtures")


class PlanRisk(unittest.TestCase):
    def setUp(self):
        with open(os.path.join(FIX, "plan_sample.json")) as fh:
            self.result = plan_risk.analyse(json.load(fh))

    def test_counts(self):
        c = self.result["counts"]
        self.assertEqual((c["create"], c["update"], c["replace"], c["delete"]), (1, 1, 2, 1))

    def test_findings(self):
        kinds = {(f["address"], f["kind"], f["severity"]) for f in self.result["findings"]}
        self.assertIn(("google_compute_subnetwork.gke", "replace", "high"), kinds)
        self.assertIn(("google_project_iam_binding.viewers", "authoritative-iam", "high"), kinds)
        self.assertIn(("aws_s3_bucket.old", "delete", "high"), kinds)
        self.assertIn(("random_id.x", "replace", "medium"), kinds)

    def test_fail_on(self):
        with redirect_stdout(io.StringIO()):
            rc = plan_risk.main([os.path.join(FIX, "plan_sample.json"), "--fail-on", "high"])
        self.assertEqual(rc, 1)


class PlanRiskRefactor(unittest.TestCase):
    def test_refactors_and_drift(self):
        with open(os.path.join(FIX, "plan_refactor.json")) as fh:
            r = plan_risk.analyse(json.load(fh))
        self.assertEqual((r["counts"]["import"], r["counts"]["move"]), (1, 1))
        kinds = {f["kind"] for f in r["findings"]}
        self.assertIn("drift", kinds)
        md = plan_risk.to_markdown(r)
        self.assertIn("delete_because_no_resource_config", md)
        self.assertIn("Refactor check: 1 delete/replace", md)


class CidrCheck(unittest.TestCase):
    def run_cli(self, *args):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = cidr_check.main(list(args))
        return rc, buf.getvalue()

    def test_leaf_conflict_and_within(self):
        rc, out = self.run_cli("--allocated", os.path.join(FIX, "existing_ranges.txt"),
                               "--within", "10.0.0.0/16",
                               "--new", "10.0.16.0/24=bad", "--new", "10.1.0.0/24=outside")
        self.assertEqual(rc, 1)
        self.assertIn("inside leaf allocation", out)
        self.assertIn("outside every --within", out)

    def test_clean(self):
        rc, out = self.run_cli("--allocated", os.path.join(FIX, "existing_ranges.txt"),
                               "--within", "10.0.0.0/16", "--new", "10.0.48.0/20=ok")
        self.assertEqual(rc, 0, out)

    def test_report_duplicates(self):
        rc, out = self.run_cli("--scan", os.path.join(FIX, "tfrepo"), "--report")
        self.assertIn("appears in 2 files", out)


class ReadonlyGuard(unittest.TestCase):
    ALLOW = [
        'kubectl get pods -A | grep -E "Crash|Error"',
        "kubectl -n ns logs deploy/x --since=1h 2>&1 | tail -50",
        "terraform plan -out=tfplan",
        "terraform fmt -check -diff",
        "gcloud container clusters describe c --region r",
        "aws eks describe-cluster --name x",
        "az aks show -g g -n n",
        'curl -s -G http://vm.example.com/api/v1/query --data-urlencode "query=up"',
        "helm -n x list",
        "git status && git log -5",
        "cat f 2>/dev/null",
    ]
    BLOCK = [
        "kubectl -n x delete pod y", "kubectl exec -it p -- sh", "kubectl logs -f p",
        "terraform apply", "terraform state rm x", "terraform fmt",
        "gcloud compute networks subnets update x", "aws s3 cp a s3://b",
        "curl -X POST http://x", "curl -d a=b http://x", "echo hi > /tmp/x",
        "ls $(whoami)", 'python3 -c "import os"', "rm -rf /tmp/x", "sed -i s/a/b/ f",
        "git push", "helm upgrade x y", "sleep 5 &", "kubectl get pods; kubectl delete ns x",
        "sudo kubectl get pods",
    ]

    def test_allow(self):
        for c in self.ALLOW:
            self.assertIsNone(readonly_guard.check(c), c)

    def test_block(self):
        for c in self.BLOCK:
            self.assertIsNotNone(readonly_guard.check(c), c)


class CostBreakdown(unittest.TestCase):
    def run_cli(self, *args):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = cost_breakdown.main([os.path.join(FIX, "spend_sample.csv"), *args])
        return rc, buf.getvalue()

    def test_breakdown(self):
        rc, out = self.run_cli("--cost", "spend", "--group", "model", "--time", "start_time",
                               "--status", "status", "--hash", "prompt_hash")
        self.assertEqual(rc, 0)
        self.assertIn("| 1 | big-model | $0.2500 | 99.2%", out)
        self.assertIn("1 failed requests (20.0%)", out)
        self.assertIn("1 hashes repeat", out)

    def test_prices_and_whatif(self):
        rc, out = self.run_cli("--group", "model", "--in", "prompt_tokens", "--out", "completion_tokens",
                               "--prices", os.path.join(FIX, "prices_sample.csv"),
                               "--whatif", "big-model=small-model")
        self.assertEqual(rc, 0)
        self.assertIn("cost computed from", out)
        self.assertIn("| big-model | small-model |", out)

    def test_missing_column(self):
        rc, _ = self.run_cli("--cost", "nope")
        self.assertEqual(rc, 2)


if __name__ == "__main__":
    unittest.main()
