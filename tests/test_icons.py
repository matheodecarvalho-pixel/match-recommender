import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from build_icons import SITE, bundle


def test_icons_js_matches_the_svg_files():
    # Run `python scripts/build_icons.py` after editing anything in site/icons/.
    assert (SITE / "js" / "shared" / "icons.js").read_text(encoding="utf-8") == bundle()


def test_every_icon_class_used_has_a_drawing():
    import re
    names = {p.stem for p in (SITE / "icons").glob("*.svg")}
    html = (SITE / "index.html").read_text(encoding="utf-8")
    js = "\n".join(p.read_text(encoding="utf-8") for p in sorted((SITE / "js").rglob("*.js")))
    used = set(re.findall(r'class="icon i-([\w-]+)', html)) | set(re.findall(r'icon\("([\w-]+)"', js))
    used |= {f"style-{k}" for k in re.findall(r'^  (\w+): \["style-', js, re.M)}
    assert used, "no icons found"
    assert {u.replace("_", "-") for u in used} <= names
