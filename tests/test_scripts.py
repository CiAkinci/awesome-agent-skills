"""End-to-end tests: every script is run the way an agent runs it."""
import ast
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / "skills"
SCRIPTS = sorted(SKILLS.glob("*/scripts/*.py"))
ENV = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull, "PYTHONIOENCODING": "utf-8",
       "GIT_AUTHOR_NAME": "Ada", "GIT_AUTHOR_EMAIL": "ada@example.com", "GIT_COMMITTER_NAME": "Ada", "GIT_COMMITTER_EMAIL": "ada@example.com"}


class Case(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name).resolve()

    def tearDown(self):
        self._tmp.cleanup()

    def write(self, name, text):
        p = self.dir / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
        return p

    def run_script(self, script, *args, code=0):
        r = subprocess.run([sys.executable, str(SKILLS / script)] + [str(a) for a in args], cwd=self.dir, env=ENV,
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL)
        out = r.stdout.decode("utf-8")
        self.assertEqual(r.returncode, code, out + r.stderr.decode("utf-8", "replace"))
        return out

    def git(self, *args):
        subprocess.run(["git"] + list(args), cwd=self.dir, env=ENV, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def commit(self, message):
        self.git("add", "-A")
        self.git("commit", "-q", "--allow-empty", "-m", message)


class Promises(unittest.TestCase):
    """What the README promises about every script."""

    def test_every_skill_ships_a_script(self):
        for d in SKILLS.iterdir():
            if d.is_dir():
                self.assertTrue(list(d.glob("scripts/*.py")), d.name)

    def test_standard_library_only_and_no_network(self):
        network = {"socket", "ssl", "http", "urllib", "ftplib", "smtplib", "xmlrpc", "asyncio", "requests"}
        allowed = {"argparse", "ast", "collections", "csv", "datetime", "difflib", "html", "json", "math", "os", "pathlib",
                   "re", "shlex", "signal", "subprocess", "sys", "time", "unicodedata", "xml"}
        for s in SCRIPTS:
            for node in ast.walk(ast.parse(s.read_text(encoding="utf-8"))):
                names = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module] if isinstance(node, ast.ImportFrom) else []
                for n in names:
                    top = n.split(".")[0]
                    self.assertNotIn(top, network, s)
                    self.assertIn(top, allowed, s)

    def test_help_works(self):
        for s in SCRIPTS:
            r = subprocess.run([sys.executable, str(s), "--help"], stdout=subprocess.PIPE, env=ENV)
            self.assertEqual(r.returncode, 0, s)
            self.assertIn(b"Exit codes", r.stdout, s)

    def test_manifests_agree(self):
        load = lambda p: json.loads((ROOT / p).read_text(encoding="utf-8"))
        plugin = load("plugin.json")
        self.assertEqual(load("gemini-extension.json")["version"], plugin["version"])
        self.assertEqual(load("gemini-extension.json")["name"], plugin["name"])
        for p in (".claude-plugin/marketplace.json", ".cursor-plugin/marketplace.json", ".agents/plugins/marketplace.json"):
            self.assertEqual(load(p)["plugins"][0]["name"], plugin["name"], p)

    def test_readme_lists_every_skill(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        gallery = (ROOT / "examples/README.md").read_text(encoding="utf-8")
        for d in SKILLS.iterdir():
            if d.is_dir():
                self.assertIn("skills/%s" % d.name, readme)
                self.assertIn("../skills/%s)" % d.name, gallery)
                for folder in ("badges", "demos"):
                    self.assertTrue((ROOT / "assets" / folder / (d.name + ".svg")).is_file(), d.name)


class SkillForge(Case):
    S = "skill-forge/scripts/skill_lint.py"

    def test_flags_errors_and_harness_lock_in(self):
        self.write("s/bad/SKILL.md", "---\nname: Other_Name\ndescription: Does things.\ncontext: fork\n---\nUse the WebFetch tool. Read [x](references/no.md) in /Users/alice/x.\n")
        r = json.loads(self.run_script(self.S, "s", "--json", code=1))[0]
        text = " ".join(r["errors"] + r["warnings"])
        for part in ("lowercase", "does not match folder", "broken link", "WebFetch", "'context'", "/Users/alice", "never says when"):
            self.assertIn(part, text)

    def test_unquoted_colon_is_an_error(self):
        self.write("s/a/SKILL.md", "---\nname: a\ndescription: Use when: always\n---\nx\n")
        self.assertIn("must be quoted", self.run_script(self.S, "s/a", code=1))

    def test_block_scalar_description(self):
        self.write("s/a/SKILL.md", "---\nname: a\ndescription: >\n  Formats the monthly report for finance.\n  Use when the user asks for it.\n---\nx\n")
        self.assertIn("0 error(s), 0 warning(s)", self.run_script(self.S, "s/a"))

    def test_scaffold_passes_its_own_lint(self):
        self.run_script(self.S, "--new", "my-skill", "--in", "s")
        self.assertIn("0 error(s), 0 warning(s)", self.run_script(self.S, "s"))
        self.run_script(self.S, "--new", "my-skill", "--in", "s", code=2)
        self.run_script(self.S, "--new", "Bad_Name", "--in", "s", code=2)


class AgentsMd(Case):
    S = "agents-md/scripts/agents_md_check.py"

    def test_finds_stale_lines(self):
        self.write("package.json", '{"scripts": {"test": "x"}}')
        self.write("Makefile", "build:\n\ttrue\n")
        self.write("src/app.ts", "")
        self.write("AGENTS.md", "Run `npm run test`, `npm run lint`, `make build` or `make deploy`.\nSee `src/app.ts`, `src/old.ts`, `read/write`.\n")
        out = self.run_script(self.S, ".", code=1)
        for part in ("no such package script: lint", "no such make target: deploy", "path does not exist: src/old.ts", "3 problem(s)"):
            self.assertIn(part, out)

    def test_drift_and_import(self):
        lines = ["- rule number %d about the project" % i for i in range(20)]
        self.write("AGENTS.md", "\n".join(lines))
        self.write("CLAUDE.md", "\n".join(lines[:15] + ["- changed"] * 5))
        self.assertIn("drift: AGENTS.md and CLAUDE.md", self.run_script(self.S, ".", code=1))
        self.write("CLAUDE.md", "@AGENTS.md\n")
        self.run_script(self.S, ".")

    def test_no_false_alarms(self):
        self.write("package.json", '{"scripts": {"build": "x"}}')
        self.write("Makefile", "build test: src\n\ttrue\n")
        self.write("AGENTS.md", "`make test`, `npm run -s build`, `bun run src/x.ts`, `/etc/nginx/nginx.conf`, `dist/app.js`, `path/to/file.ts`\n")
        self.run_script(self.S, ".")
        self.write("AGENTS.md", "`make deploy`\n")
        self.run_script(self.S, ".", code=1)
        self.write("Makefile", "include more.mk\n")
        self.run_script(self.S, ".")


class CodebaseMap(Case):
    def test_hubs_hotspots_entry_points(self):
        self.git("init", "-q")
        self.write("src/db.ts", "export const db = 1\n" * 5)
        for n in ("a", "b", "c"):
            self.write("src/%s.ts" % n, "import { db } from './db'\n")
        self.write("src/index.ts", "import './a'\n")
        self.write("pkg/util.py", "x = 1\n")
        self.write("pkg/one.py", "from pkg.util import x\n")
        self.write("pkg/two.py", "from . import util\n")
        self.commit("one")
        self.write("src/db.ts", "export const db = 2\n" * 9)
        self.commit("two")
        m = json.loads(self.run_script("codebase-map/scripts/map_repo.py", ".", "--json"))
        self.assertEqual(m["hubs"][0], [3, "src/db.ts"])
        self.assertIn([2, "pkg/util.py"], m["hubs"])
        self.assertEqual(m["hotspots"][0], {"file": "src/db.ts", "commits": 2, "lines": 10})
        self.assertIn("src/index.ts", m["entry_points"])


class RootCause(Case):
    S = "root-cause/scripts/repeat.py"

    def test_groups_flaky_failures(self):
        self.write("flaky.py", "import pathlib, sys\np = pathlib.Path('n'); n = int(p.read_text()) if p.exists() else 0\np.write_text(str(n + 1))\nsys.exit('Error: port %d refused' % (9000 + n) if n % 4 == 0 else 0)\n")
        r = json.loads(self.run_script(self.S, "-n", 20, "--json", "--", sys.executable, "flaky.py", code=1))
        self.assertEqual((r["runs"], r["failed"], len(r["failures"])), (20, 5, 1))
        self.assertIn("11 clean runs", r["verdict"])

    def test_verdicts(self):
        ok, bad = (sys.executable, "-c", "pass"), (sys.executable, "-c", "raise SystemExit(3)")
        self.assertIn("Not proven yet", self.run_script(self.S, "-n", 5, "--baseline", 0.2, "--", *ok))
        self.assertIn("95% confidence it is fixed", self.run_script(self.S, "-n", 14, "--baseline", 0.2, "--", *ok))
        self.assertIn("deterministic", self.run_script(self.S, "-n", 3, "--", *bad, code=1))
        self.assertIn("run 1", self.run_script(self.S, "-n", 9, "--until-fail", "--", *bad, code=1))
        self.run_script(self.S, "-n", 2, "--", "no-such-command-xyz", code=2)

    @unittest.skipUnless(hasattr(os, "killpg"), "needs process groups")
    def test_timeout_stops_child_processes(self):
        self.write("hang.sh", "sh -c 'sleep 2; echo alive >> late' &\necho started\nwait\n")
        out = self.run_script(self.S, "-n", 1, "--timeout", 0.5, "--", "sh", "hang.sh", code=1)
        self.assertIn("started", out)
        self.assertIn("timed out", out)
        time.sleep(2)
        self.assertFalse((self.dir / "late").exists())


class TestTheDiff(Case):
    S = "test-the-diff/scripts/diff_coverage.py"

    def setUp(self):
        super().setUp()
        self.git("init", "-q", "-b", "main")
        self.write("src/pay.py", "a = 1\nb = 2\n")
        self.commit("base")
        self.git("checkout", "-q", "-b", "feature")
        self.write("src/pay.py", "a = 1\nb = 2\nc = 3\nd = 4\n")
        self.write("src/new.py", "z = 1\n")
        self.write("tests/test_pay.py", "pass\n")
        self.write("NOTES.md", "text\n")
        self.commit("change")

    def check(self, report):
        r = json.loads(self.run_script(self.S, report, "--json", "--min", 80, code=1))
        self.assertEqual((r["covered"], r["measured"], r["not_in_report"]), (1, 2, ["src/new.py"]))
        self.assertEqual(r["missed"][0]["ranges"], [{"from": 4, "to": 4, "code": ["d = 4"]}])

    def test_all_formats(self):
        self.check(self.write("lcov.info", "SF:%s\nDA:1,1\nDA:2,0\nDA:3,2\nDA:4,0\nend_of_record\n" % (self.dir / "src/pay.py")))
        self.check(self.write("coverage.json", json.dumps({"files": {"src/pay.py": {"executed_lines": [1, 3], "missing_lines": [2, 4]}}})))
        self.check(self.write("cov.xml", '<coverage><class filename="pay.py"><line number="3" hits="1"/><line number="4" hits="0"/></class></coverage>'))
        self.check(self.write("cover.out", "mode: set\nexample.com/m/src/pay.py:3.1,3.9 1 1\nexample.com/m/src/pay.py:4.1,4.9 1 0\n"))

    def test_no_false_comfort(self):
        other = self.write("c.json", json.dumps({"files": {"src/other.py": {"executed_lines": [1], "missing_lines": []}}}))
        self.write("src/unknown.py", "y = 1\n")
        out = self.run_script(self.S, other, "--min", 80, code=1)
        self.assertIn("(0%)", out)
        self.assertIn("were not compared: src/unknown.py", out)
        self.run_script(self.S, other, "--base", "no-such-branch", code=2)
        self.run_script(self.S, self.write("bad.json", "{"), code=2)


class SafeToPublish(Case):
    S = "safe-to-publish/scripts/preflight.py"

    def test_finds_and_redacts(self):
        key = "AKIA" + "QWERTYUIOPASDFGH"
        self.git("init", "-q")
        self.write("config.py", "KEY = '%s'\nurl = 'http://192.168.1.20'\n" % key)
        self.write(".env", "A=1\n")
        self.commit("oops")
        self.write("config.py", "import os\nKEY = os.environ['KEY']\n")
        (self.dir / ".env").unlink()
        self.write("LICENSE", "MIT")
        self.commit("remove key")
        self.assertIn("History was not scanned", self.run_script(self.S, "."))
        out = self.run_script(self.S, ".", "--history", code=1)
        self.assertIn("AWS access key", out)
        self.assertIn("sensitive file in history", out)
        self.assertIn("ada@example.com", out)
        self.assertNotIn(key, out)

    def test_shows_the_line_without_any_secret(self):
        key, other = "AKIA" + "QWERTYUIOPASDFGH", "wJalr9XUtnFEMI7K8MDENGbPxRfiCY" + "zK4q"
        passwords = ["Tr4il-map!9xQ", "b7Kd!wPz3-Lu"]
        self.git("init", "-q")
        self.write("LICENSE", "MIT")
        self.write("deploy.js", "const old = ['%s', '%s'] // staging user\n" % (key, other))
        self.write("db.py", "".join("password = '%s'\n" % p for p in passwords))
        self.commit("oops")
        for extra in ([], ["--json"]):
            out = self.run_script(self.S, ".", "--history", *extra, code=1)
            self.assertIn("const old = ['AKIA************'", out)
            self.assertIn("// staging user", out)
            for secret in [key, other] + passwords:
                self.assertNotIn(secret, out)
                self.assertNotIn(secret[:6], out)
        self.assertEqual(self.run_script(self.S, ".", "--history", code=1).count("db.py (commit"), 2)

    def leak(self, name, text):
        self.git("init", "-q")
        self.write("LICENSE", "MIT")
        self.write(name, text)
        self.commit("x")
        return self.run_script(self.S, ".", code=1)

    def test_secret_key_names(self):
        value = "wJalr9XUtnFEMI7K8MDENGbPxRfiCY" + "zK4q"
        names = ("SECRET_KEY", "aws_secret_access_key", "secretAccessKey", "SECRET_KEY_BASE")
        out = self.leak("s.py", "".join("%s = '%s'\n" % (n, value) for n in names))
        self.assertIn("BLOCKERS (4)", out)
        self.assertNotIn(value[:6], out)

    def test_long_lines_and_samples_do_not_hide_a_key(self):
        key, password = "AKIA" + "QWERTYUIOPASDFGH", "Tr4il-map!9xQ"
        code = "var a=1;" * 700
        self.assertIn("AWS access key", self.leak("a.js", "x = ['AKIAIOSFODNN7" + "EXAMPLE', '%s']\n" % key))
        for gap in (0, 30, 380, 395, 400, 405, 410):
            for text in ("password='%s';%sk='%s';%s" % (password, "b" * gap, key, code), "k='%s';%spassword='%s';%s" % (key, "b" * gap, password, code)):
                out = self.leak("a.js", code + text + "\n")
                self.assertIn("AWS access key", out)
                for secret in (key[4:10], password[:6], password[-6:]):
                    self.assertNotIn(secret, out)

    def test_history_in_odd_repos(self):
        self.git("init", "-q")
        self.git("config", "diff.noprefix", "true")
        self.write("LICENSE", "MIT")
        self.write("id_rsa", "x")
        self.commit("oops")
        (self.dir / "id_rsa").unlink()
        self.commit("clean")
        self.assertIn("id_rsa (commit", self.run_script(self.S, ".", "--history", code=1))
        self.git("clone", "-q", "--depth", "1", "file://%s" % self.dir, "copy")
        self.assertIn("shallow clone", self.run_script(self.S, "copy", "--history"))

    def test_not_a_repo_is_a_usage_error(self):
        self.run_script(self.S, ".", code=2)

    def test_placeholders_are_ignored(self):
        self.git("init", "-q")
        self.write("LICENSE", "MIT")
        self.write("README.md", "api_key = 'your-api-key-goes-here'\npostgres://user:${PASSWORD}@db/x\nexport HOME=/home/user\n")
        self.write(".env.example", "KEY=\n")
        self.commit("docs")
        self.assertIn("No blockers found", self.run_script(self.S, ".", "--history"))


class ReleaseNotes(Case):
    S = "release-notes/scripts/collect_changes.py"

    def test_groups_and_version(self):
        self.git("init", "-q")
        self.commit("feat: start")
        self.git("tag", "v1.2.3")
        self.commit("fix(auth): keep session (#12)\n\nFixes #9")
        self.commit("chore: tidy")
        r = json.loads(self.run_script(self.S, "--json"))
        self.assertEqual((r["from"], r["suggested_version"]), ("v1.2.3", "v1.2.4"))
        self.assertEqual({k: r["changes"]["fix"][0][k] for k in ("text", "scope", "pr", "issues")}, {"text": "keep session", "scope": "auth", "pr": 12, "issues": ["9"]})
        self.commit("feat: export")
        self.assertIn("suggested version: v1.3.0", self.run_script(self.S))
        self.commit("feat!: drop XML\n\nBREAKING CHANGE: use JSON\ninstead")
        out = self.run_script(self.S)
        self.assertIn("suggested version: v2.0.0", out)
        self.assertIn("migration: use JSON instead", out)


class DemoRepo(Case):
    """The gallery in examples/ depends on these findings."""

    def test_skills_find_the_planted_problems(self):
        subprocess.run(["sh", str(ROOT / "examples/make_demo_repo.sh"), str(self.dir / "shop")], env=ENV, check=True, stdout=subprocess.DEVNULL)
        self.dir = self.dir / "shop"
        self.assertIn("AWS access key", self.run_script(SafeToPublish.S, ".", "--history", code=1))
        self.assertIn("suggested version: v2.0.0", self.run_script(ReleaseNotes.S, "--to", "main"))
        self.assertIn("src/checkout.js", self.run_script(AgentsMd.S, ".", code=1))
        self.assertIn("src/money.js", self.run_script("codebase-map/scripts/map_repo.py", "."))
        self.assertIn("superseded by 0003", self.run_script("decision-record/scripts/adr.py", "list"))


class DecisionRecord(Case):
    S = "decision-record/scripts/adr.py"

    def test_lifecycle(self):
        self.run_script(self.S, "new", "Kuyruk için Postgres kullan")
        first = self.dir / "docs/decisions/0001-kuyruk-icin-postgres-kullan.md"
        self.assertTrue(first.is_file())
        self.run_script(self.S, "new", "Move to Redis", "--supersedes", 1)
        self.assertIn("superseded by [0002](0002-move-to-redis.md)", first.read_text(encoding="utf-8"))
        self.assertIn("superseded by 0002", self.run_script(self.S, "list"))
        self.run_script(self.S, "check")
        second = self.dir / "docs/decisions/0002-move-to-redis.md"
        second.write_text(second.read_text(encoding="utf-8").replace("Status: proposed", "Status: accepted"), encoding="utf-8")
        self.assertIn("still contains TODO", self.run_script(self.S, "check", code=1))
        self.run_script(self.S, "new", "x", "--supersedes", 99, code=2)


class CsvDetective(Case):
    S = "csv-detective/scripts/profile_csv.py"

    def test_finds_planted_problems(self):
        rows = ["id,zip,city,amount,date"] + ["%d,0%d,Berlin,%d,2026-01-%02d" % (i, 1000 + i, 20 + i, i) for i in range(1, 21)]
        rows += ["21,01021,berlin ,N/A,03/04/2026", "22,01022,Munich,99999,2026-01-22", "22,01022,Munich,99999,2026-01-22", "23,01023"]
        self.write("d.csv", "\n".join(rows) + "\n")
        out = self.run_script(self.S, "d.csv")
        for part in ("24 rows", "wrong number of fields, first at line 25", "1 fully duplicated", "start with 0", "'Berlin' = 'berlin'", "'N/A' x1", "cannot tell day/month", "far outlier"):
            self.assertIn(part, out)

    def test_european_export(self):
        (self.dir / "e.csv").write_bytes("ürün;tutar\nçay;1.234,50\nkahve;12,00\n".encode("utf-8-sig"))
        r = json.loads(self.run_script(self.S, "e.csv", "--json"))
        self.assertEqual((r["delimiter"], r["columns"][0]["column"], r["columns"][1]["stats"]["max"]), (";", "ürün", 1234.5))

    def test_delimiter_and_empty_file(self):
        self.write("t.tsv", "a\tb\n1\t2\n")
        self.assertIn("2 columns", self.run_script(self.S, "t.tsv", "--delimiter", "\\t"))
        self.run_script(self.S, "t.tsv", "--delimiter", "ab", code=2)
        self.run_script(self.S, self.write("e.csv", ""), code=2)


class I18nSync(Case):
    S = "i18n-sync/scripts/i18n_check.py"

    def test_errors_and_plurals(self):
        self.write("l/en.json", json.dumps({"hi": "Hello {name}", "bye": "Bye", "b": "<b>Go</b> now", "n_one": "{{count}} file", "n_other": "{{count}} files", "icu": "{n, plural, one {# item for {who}} other {# items for {who}}}"}))
        self.write("l/tr.json", json.dumps({"hi": "Merhaba {isim}", "b": "Şimdi git", "n_other": "{{count}} dosya", "icu": "{n, plural, other {{who} için # öğe}}", "old": "x"}))
        r = json.loads(self.run_script(self.S, "l", "--json", code=1))["locales"]["tr"]
        self.assertEqual({e["key"]: e["problem"] for e in r["errors"]}, {"hi": "lost name; unknown isim", "bye": "missing", "b": "HTML tags differ from the base text"})
        self.assertEqual([w["key"] for w in r["warnings"]], ["old"])

    def test_plural_forms_of_other_languages(self):
        self.write("l/en.json", json.dumps({"n_one": "One file", "n_other": "{{count}} files for {{who}}"}))
        self.write("l/fr.json", json.dumps({"n_one": "{{count}} fichier", "n_other": "{{count}} fichiers pour {{who}}"}))
        self.write("l/pl.json", json.dumps({"n_one": "Jeden plik", "n_few": "{{count}} pliki dla {{kto}}", "n_other": "{{count}} pliku dla {{who}}"}))
        r = json.loads(self.run_script(self.S, "l", "--json", code=1))["locales"]
        self.assertEqual(r["fr"]["errors"], [])
        self.assertEqual(r["pl"]["errors"], [{"key": "n_few", "problem": "lost who; unknown kto"}])

    def test_folder_layout(self):
        for loc in ("en", "pt-BR"):
            self.write("l/%s/common.json" % loc, '{"a": {"b": "%d %s"}}')
        self.assertIn("pt-BR  100% translated, 0 error(s)", self.run_script(self.S, "l"))


class AccessiblePalette(Case):
    S = "accessible-palette/scripts/contrast.py"

    def test_known_ratios_and_fix(self):
        self.assertIn("21.00:1", self.run_script(self.S, "#000", "#fff"))
        r = json.loads(self.run_script(self.S, "#777777", "white", "--json", code=1))[0]
        self.assertEqual(r["ratio"], 4.47)
        self.run_script(self.S, r["suggestion"], "white")
        for c in ("#ff6b35", "#f4c430", "#00aaff", "hsl(120, 80%, 60%)"):
            s = json.loads(self.run_script(self.S, c, "#ffffff", "--json", code=1))[0]["suggestion"]
            self.run_script(self.S, s, "#ffffff")

    def test_css_variables(self):
        self.write("a.css", ":root { --muted: #aaa; }\n/* x */\n.card {\n  color: var(--muted);\n  background: #fff;\n}\n.ok { color: #000; background: #fff }\n")
        out = self.run_script(self.S, "--css", "a.css", code=1)
        self.assertIn("a.css:3 .card", out)
        self.assertIn("2 pair(s), 1 below", out)

    def test_css_formats(self):
        self.write("b.css", ".a { color: oklch(0.8 0 0); background: #fff }\n.b { color: rgb(0 0 0 / 50%); background: #fff }\n.c { color: inherit; background: #fff }\n")
        out = self.run_script(self.S, "--css", "b.css", code=1)
        self.assertIn("1 pair(s), 1 below", out)
        self.assertIn("1 pair(s) could not be read", out)
        self.assertIn("b.css:2 .b", out)
        for color, same in (("oklch(0.628 0.2577 29.23)", "#ff0000"), ("oklch(100% 0 none)", "#ffffff")):
            self.assertEqual(json.loads(self.run_script(self.S, color, "#000", "--json"))[0]["text"], same)


class ReadmeVisuals(Case):
    def test_terminal_picture_is_safe(self):
        code = "print('\\x1b[31m<script>alert(1)</script>\\x1b[0m & done')"
        self.run_script("readme-visuals/scripts/terminal_svg.py", "-o", "a.svg", "--animate", "--", sys.executable, "-c", code)
        svg = (self.dir / "a.svg").read_text(encoding="utf-8")
        self.assertNotIn("<script>", svg)
        self.assertIn("&lt;script&gt;", svg)
        self.assertIn("prefers-reduced-motion", svg)
        self.assertIn("1 file(s), 0 error(s)", self.run_script("readme-visuals/scripts/svg_check.py", "a.svg"))

    def test_control_characters_do_not_break_the_picture(self):
        code = r"print('a\x07 N\x08N \x1b[>4;2mok\x1b= \x1b[1mbold\x1b[0m \x1b[')"
        self.run_script("readme-visuals/scripts/terminal_svg.py", "-o", "c.svg", "--prompt", "x", "--", sys.executable, "-c", code)
        text = "".join(ET.parse(str(self.dir / "c.svg")).getroot().itertext())
        self.assertIn("a N ok bold", re.sub(r" +", " ", text))

    def test_links_that_github_accepts(self):
        (self.dir / ".git").mkdir()
        self.write("assets/my pic.png", "x")
        self.write("docs/README.md", "![a](/assets/my%20pic.png)\n<img src='../assets/my%20pic.png' alt='a'>\n<!-- ![](gone.png) -->\n`![x](y.png)`\n")
        self.assertIn("1 file(s), 0 error(s)", self.run_script("readme-visuals/scripts/svg_check.py", "docs"))

    def test_checker_catches_what_github_blocks(self):
        self.write("b.svg", '<svg xmlns="http://www.w3.org/2000/svg"><script/><foreignObject/><image href="https://x.test/a.png"/></svg>')
        self.write("README.md", '![](missing.png)\n<img src="b.svg" alt="">\n')
        out = self.run_script("readme-visuals/scripts/svg_check.py", ".", code=1)
        for part in ("<script>", "<foreignObject>", "external file", "no viewBox", "image not found: missing.png", "without alt text"):
            self.assertIn(part, out)
        self.assertNotIn("alt text: b.svg", out)


if __name__ == "__main__":
    unittest.main()
