"""Keeps the project tidy and safe: small files, no broken links between them, no secrets, no unsafe HTML."""
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
MAX_LINES = 300
# Older files that are over the limit. They may shrink, never grow. Remove a line once its file is split.
TOO_LONG_TODAY = {"scripts/classify_styles.py": 467, "scripts/build.py": 360, "scripts/team_pages.py": 351,
                  "scripts/score.py": 340, "nba/score_nba.py": 326}
OUR_FILE = re.compile(r'(?:href|src)="([^":?]+\.(?:css|js))"')


def tracked():
    out = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=ROOT, capture_output=True, text=True, check=True)
    return [ROOT / line for line in out.stdout.splitlines() if (ROOT / line).is_file()]


def test_no_file_over_the_limit():
    for path in tracked():
        name = path.relative_to(ROOT).as_posix()
        if path.suffix in {".py", ".js", ".css"}:
            lines = len(path.read_text(encoding="utf-8").splitlines())
            assert lines <= TOO_LONG_TODAY.get(name, MAX_LINES), f"{name} has {lines} lines: split it by job"


def test_every_css_and_js_file_is_used_and_exists():
    used = set()
    for page in SITE.rglob("*.html"):
        for link in OUR_FILE.findall(page.read_text(encoding="utf-8")):
            target = (page.parent / link).resolve()
            assert target.is_file(), f"{page.name} asks for {link}, which does not exist"
            used.add(target)
    ours = set((SITE / "js").rglob("*.js")) | set((SITE / "css").glob("*.css"))
    assert ours == used, f"not used by any page: {sorted(p.name for p in ours - used)}"


def test_main_js_is_the_last_script_on_each_sport_page():
    for page in ("index.html", "nba/index.html", "nfl/index.html"):
        scripts = [s for s in OUR_FILE.findall((SITE / page).read_text(encoding="utf-8")) if s.endswith(".js")]
        assert scripts[-1].endswith("/main.js")


def test_no_secret_in_the_repo():
    secret = re.compile(r"sb_secret_\w{6}|ghp_\w{20}|github_pat_\w{20}|AKIA[A-Z0-9]{16}|sk-[A-Za-z0-9]{20}|-----BEGIN [A-Z ]*PRIVATE KEY")
    for path in tracked():
        assert not path.name.startswith(".env"), f"{path.name} must never be committed"
        if path.suffix in {".py", ".js", ".html", ".json", ".yml", ".md", ".sql", ".sh", ".css"}:
            assert not secret.search(path.read_text(encoding="utf-8")), f"secret-looking text in {path.name}"


def test_no_raw_html_from_data():
    for path in (SITE / "js").rglob("*.js"):
        if path.name != "icons.js":  # generated from our own SVG files
            assert not re.search(r"innerHTML|outerHTML|insertAdjacentHTML|document\.write|\beval\(", path.read_text(encoding="utf-8")), path.name


def test_every_table_has_row_level_security():
    sql = (ROOT / "supabase" / "schema.sql").read_text(encoding="utf-8").lower()
    for table in re.findall(r"create table (?:if not exists )?([\w.]+)", sql):
        assert f"alter table {table} enable row level security" in sql, table
