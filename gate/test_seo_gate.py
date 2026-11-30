import io
import unittest
import unittest.mock
from contextlib import redirect_stdout

import seo_gate

REPO, SHA, BRANCH, PR = "kadet-hub/registry", "a" * 40, "feat/x", "7"
ENV = {"REPO": REPO, "PR": PR, "HEAD_SHA": SHA}
EVIL = ".github/workflows/evil.yml"


def change(name, status="modified", previous=None):
    f = {"filename": name, "status": status}
    if previous:
        f["previous_filename"] = previous
    return f


def run(n=1, status="completed", conclusion="success", **fields):
    """A seo-guard run of this pull request's head; fields replace what a spoof changes."""
    r = {"id": n, "name": "seo-guard", "path": seo_gate.SEO_GUARD, "event": "pull_request", "head_sha": SHA,
         "head_branch": BRANCH, "head_repository": {"full_name": REPO}, "status": status, "conclusion": conclusion,
         "html_url": f"https://github.com/{REPO}/actions/runs/{n}"}
    r.update(fields)
    return r


class Api:
    """The API paths seo_gate may read; the runs answer with one snapshot per read, the last one repeated."""

    def __init__(self, files, snapshots=((),), head_repo=REPO, head_sha=SHA, changed=None):
        self.files, self.snapshots, self.paths = files, list(snapshots), []
        self.pr = {"head": {"sha": head_sha, "ref": BRANCH, "repo": head_repo and {"full_name": head_repo}},
                   "changed_files": len(files) if changed is None else changed}

    def __call__(self, path, paginate=False):
        self.paths.append(path)
        if path == f"repos/{REPO}/pulls/{PR}/files?per_page=100" and paginate:
            return self.files
        if path == f"repos/{REPO}/pulls/{PR}":
            return self.pr
        if path == f"repos/{REPO}/actions/workflows/seo-guard.yml/runs?head_sha={SHA}&event=pull_request&per_page=100":
            reads = sum("/actions/" in p for p in self.paths)
            return {"workflow_runs": list(self.snapshots[min(reads, len(self.snapshots)) - 1])}
        raise AssertionError(f"seo_gate read {path}")

    def runs_read(self):
        return sum("/actions/" in p for p in self.paths)


class Clock:
    def __init__(self):
        self.now, self.sleeps = 0.0, 0

    def __call__(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds
        self.sleeps += 1


def decide(api, env=ENV):
    clock = Clock()
    with redirect_stdout(io.StringIO()):
        state, message = seo_gate.decide(env, api=api, sleep=clock.sleep, clock=clock)
    return state, message, clock.sleeps


class Kind(unittest.TestCase):
    def test_entries(self):
        for files in ([change("generators/demo.yaml", "added")], [change("recipes/demo.yaml"), change("generators/a-b.yaml")],
                      [change("generators/old.yaml", "removed")], []):
            self.assertEqual(seo_gate.kind(files), "entries", files)

    def test_site(self):
        for name in ("catalog/site/content/guides/x.md", "catalog/seo_rules.json", "README.md", "docs/consumers.md",
                     ".github/actions/setup-hugo/action.yml", "generators/a/b.yaml", "generators/x.yml", "generators/x.yaml.md",
                     "xgenerators/x.yaml", ".github/workflows/seo-guard-copy.yml"):
            self.assertEqual(seo_gate.kind([change(name)]), "site", name)
        self.assertEqual(seo_gate.kind([change("generators/demo.yaml", "added"), change("catalog/view.py")]), "site")

    def test_rename_counts_both_paths(self):
        self.assertEqual(seo_gate.kind([change("generators/x.yaml", "renamed", "catalog/site/content/x.md")]), "site")
        self.assertEqual(seo_gate.kind([change("generators/x.yaml", "renamed", "recipes/x.yaml")]), "entries")

    def test_seo_guard_workflow_is_wiring(self):
        for f in (change(seo_gate.SEO_GUARD), change(seo_gate.SEO_GUARD, "removed"),
                  change(".github/workflows/old.yml", "renamed", seo_gate.SEO_GUARD),
                  change(seo_gate.SEO_GUARD, "renamed", ".github/workflows/x.yml")):
            self.assertEqual(seo_gate.kind([change("generators/demo.yaml"), f]), "wiring", f)


class Verdict(unittest.TestCase):
    def verdict(self, runs):
        return seo_gate.verdict(runs, SHA, REPO, BRANCH)[0]

    def test_success_passes(self):
        self.assertEqual(self.verdict([run()]), "pass")

    def test_no_run_waits(self):
        self.assertEqual(self.verdict([]), "wait")

    def test_unfinished_run_waits(self):
        for status in ("queued", "in_progress", "waiting", "requested", "pending"):
            self.assertEqual(self.verdict([run(status=status, conclusion=None)]), "wait", status)

    def test_other_conclusions_fail(self):
        for conclusion in ("failure", "cancelled", "timed_out", "action_required", "skipped", "neutral", "startup_failure", "stale", None):
            self.assertEqual(self.verdict([run(conclusion=conclusion)]), "fail", conclusion)

    def test_newest_run_decides(self):
        cases = (([run(1), run(2, "in_progress", None)], "wait"), ([run(1), run(2, conclusion="failure")], "fail"),
                 ([run(1, conclusion="failure"), run(2)], "pass"))
        for runs, want in cases:
            self.assertEqual(self.verdict(runs), want, runs)
            self.assertEqual(self.verdict(runs[::-1]), want, runs)

    def test_spoofs_do_not_count(self):
        spoofs = ({"path": EVIL}, {"path": EVIL, "name": "seo-guard"}, {"event": "push"}, {"event": "workflow_dispatch"},
                  {"event": "pull_request_target"}, {"event": "workflow_run"}, {"head_sha": "b" * 40}, {"head_branch": "other"},
                  {"head_repository": {"full_name": "attacker/registry"}}, {"head_repository": None})
        for fields in spoofs:
            self.assertEqual(self.verdict([run(**fields)]), "wait", fields)
            self.assertEqual(self.verdict([run(1, conclusion="failure"), run(2, **fields)]), "fail", fields)


class Decide(unittest.TestCase):
    def test_entries_pass_without_runs_also_from_a_fork(self):
        for head_repo in (REPO, "attacker/registry", None):
            api = Api([change("generators/demo.yaml", "added")], head_repo=head_repo)
            self.assertEqual(decide(api)[0], "pass", head_repo)
            self.assertEqual(api.runs_read(), 0)

    def test_wiring_fails_without_runs(self):
        api = Api([change("catalog/site/content/x.md"), change(seo_gate.SEO_GUARD)], snapshots=([run()],))
        state, message, _ = decide(api)
        self.assertEqual(state, "fail")
        self.assertIn("admin bypass", message)
        self.assertEqual(api.runs_read(), 0)

    def test_waits_for_seo_guard_then_passes(self):
        api = Api([change("catalog/site/content/x.md")], snapshots=([], [run(status="in_progress", conclusion=None)], [run()]))
        self.assertEqual(decide(api)[::2], ("pass", 2))
        self.assertEqual(api.runs_read(), 3)

    def test_failed_seo_guard_fails(self):
        self.assertEqual(decide(Api([change("catalog/x.py")], snapshots=([run(conclusion="failure")],)))[0], "fail")

    def test_deadline_fails(self):
        state, message, sleeps = decide(Api([change("catalog/x.py")], snapshots=([run(status="queued", conclusion=None)],)))
        self.assertEqual(state, "fail")
        self.assertIn("20 minutes", message)
        self.assertEqual(sleeps, seo_gate.DEADLINE // seo_gate.POLL)

    def test_spoofed_runs_only_time_out(self):
        snapshot = [run(1, path=EVIL), run(2, event="push"), run(3, head_branch="other")]
        self.assertEqual(decide(Api([change("catalog/x.py")], snapshots=(snapshot,)))[0], "fail")

    def test_fork_site_change_fails_at_once(self):
        api = Api([change("catalog/x.py")], head_repo="attacker/registry", snapshots=([run()],))
        self.assertEqual(decide(api)[0], "fail")
        self.assertEqual(api.runs_read(), 0)

    def test_moved_head_fails(self):
        api = Api([change("generators/demo.yaml")], head_sha="b" * 40)
        state, message, _ = decide(api)
        self.assertEqual(state, "fail")
        self.assertIn("moved on", message)

    def test_short_file_list_fails(self):
        self.assertEqual(decide(Api([change("generators/demo.yaml")], changed=3001))[0], "fail")

    def test_malformed_input_fails_before_any_read(self):
        for env in ({**ENV, "HEAD_SHA": "main"}, {**ENV, "PR": "7&x=1"}, {**ENV, "REPO": "kadet-hub/registry?x=1"}):
            api = Api([])
            self.assertEqual(decide(api, env)[0], "fail", env)
            self.assertEqual(api.paths, [])

    def test_exit_code(self):
        for state, code, prefix in (("pass", 0, "CI-5a: "), ("fail", 1, "::error::CI-5a: ")):
            out = io.StringIO()
            with unittest.mock.patch.object(seo_gate, "decide", return_value=(state, "m")), redirect_stdout(out):
                self.assertEqual(seo_gate.main(), code)
            self.assertEqual(out.getvalue(), prefix + "m\n")


if __name__ == "__main__":
    unittest.main()
