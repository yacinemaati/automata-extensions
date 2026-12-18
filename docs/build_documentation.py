"""
Build the exhaustive PDF documentation of automata_extensions.

    python docs/build_documentation.py

1. Every entry of ``doc_entries.SECTIONS`` is executed (in a fresh namespace
   containing the fixtures ``d`` and ``n``); the output shown in the PDF is
   the *real* output, so the documentation cannot drift from the code.
2. Exhaustiveness is checked: the build fails if a public class, method or
   function of the package has no entry.
3. An HTML file is written, then printed to PDF with a headless Chromium
   browser (Microsoft Edge or Google Chrome).
"""

from __future__ import annotations

import ast
import contextlib
import html
import importlib
import inspect
import io
import pkgutil
import re
import shutil
import subprocess
import sys
import tempfile
import time
import traceback
import warnings
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))

import automata_extensions  # noqa: E402
from doc_entries import PRELUDE, SECTIONS  # noqa: E402

OUTPUT_HTML = HERE / "documentation_automata_extensions.html"
OUTPUT_PDF = HERE / "documentation_automata_extensions.pdf"
MAX_OUTPUT_LINES = 45


# ---------------------------------------------------------------------- #
# Discovery of the public API (for the exhaustiveness check)
# ---------------------------------------------------------------------- #
def public_api():
    """Map documentation keys to Python objects for every public item."""
    api = {}
    for info in pkgutil.walk_packages(automata_extensions.__path__, "automata_extensions."):
        module = importlib.import_module(info.name)
        for name, obj in vars(module).items():
            if name.startswith("_") or getattr(obj, "__module__", None) != info.name:
                continue
            if inspect.isclass(obj):
                api[name] = obj
                for attr, value in vars(obj).items():
                    if attr.startswith("_"):
                        continue
                    if callable(value) or isinstance(value, (property, classmethod, staticmethod)):
                        api[f"{name}.{attr}"] = getattr(obj, attr, value)
            elif inspect.isfunction(obj):
                api[f"{info.name}:{name}"] = obj
    return api


def is_inherited_documentation(key, documented, api):
    """A method overriding a documented method of a base class is covered."""
    if "." not in key or ":" in key:
        return False
    cls_name, attr = key.split(".", 1)
    cls = api.get(cls_name)
    for base in getattr(cls, "__mro__", ())[1:]:
        if f"{base.__name__}.{attr}" in documented:
            return True
    return False


# ---------------------------------------------------------------------- #
# Running the examples
# ---------------------------------------------------------------------- #
def run_example(code, base_namespace):
    """Execute ``code`` like a REPL cell: stdout + repr of the last expression."""
    namespace = dict(base_namespace)
    tree = ast.parse(code)
    last = tree.body[-1] if tree.body and isinstance(tree.body[-1], ast.Expr) else None
    body = tree.body[:-1] if last is not None else tree.body
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        exec(compile(ast.Module(body, []), "<example>", "exec"), namespace)
        if last is not None:
            value = eval(compile(ast.Expression(last.value), "<example>", "eval"), namespace)
            if value is not None:
                print(repr(value))
    lines = buffer.getvalue().rstrip("\n").splitlines()
    if len(lines) > MAX_OUTPUT_LINES:
        lines = lines[:MAX_OUTPUT_LINES] + ["..."]
    return "\n".join(lines)


def complexity_of(obj):
    """The 'Complexity' section of a numpy-style docstring, if any."""
    doc = inspect.getdoc(obj) or ""
    match = re.search(r"Complexity\n-+\n(.*?)(?:\n\n|\Z)", doc, re.S)
    return " ".join(match.group(1).split()) if match else None


def signature_of(key, obj):
    name = key.split(":")[-1]
    if isinstance(obj, property) or isinstance(inspect.getattr_static(
            *_owner_and_attr(key)) if "." in key and ":" not in key else None, property):
        return f"{name}  (propriété)"
    if inspect.isclass(obj):
        bases = ", ".join(b.__name__ for b in obj.__bases__ if b is not object)
        return f"class {name}({bases})" if bases else f"class {name}"
    try:
        sig = str(inspect.signature(obj))
    except (TypeError, ValueError):
        return name
    sig = sig.replace("(self, ", "(").replace("(self)", "()").replace("(cls, ", "(")
    sig = sig.replace("(cls)", "()")
    return f"{name}{sig}"


def _owner_and_attr(key):
    cls_name, attr = key.split(".", 1)
    return API[cls_name], attr


# ---------------------------------------------------------------------- #
# HTML
# ---------------------------------------------------------------------- #
CSS = """
@page { size: A4; margin: 18mm 16mm 18mm 16mm; }
body { font-family: 'Segoe UI', Helvetica, Arial, sans-serif; font-size: 10.2pt;
       color: #1d2330; line-height: 1.42; }
h1 { font-size: 21pt; color: #12355b; border-bottom: 3px solid #12355b; padding-bottom: 4px;
     page-break-before: always; margin-top: 0; }
h1.first { page-break-before: avoid; }
h2 { font-size: 12.5pt; color: #12355b; margin: 16px 0 4px 0; font-family: Consolas, monospace; }
h3 { font-size: 12pt; color: #12355b; }
code, pre { font-family: Consolas, 'Courier New', monospace; font-size: 8.9pt; }
pre { margin: 4px 0; padding: 6px 9px; white-space: pre-wrap; word-break: break-word;
      border-radius: 4px; }
pre.code { background: #f3f6fa; border-left: 3px solid #3c78b4; }
pre.out { background: #fbfbf4; border-left: 3px solid #b4a03c; color: #3b3b2f; }
.entry { page-break-inside: avoid; margin-bottom: 12px; }
.sig { font-family: Consolas, monospace; font-size: 8.8pt; color: #5a2d82; }
.cx { font-size: 9pt; color: #6b4e16; }
.cx b { color: #6b4e16; }
.intro { background: #eef3f9; padding: 8px 12px; border-radius: 5px; }
.cover { text-align: center; padding-top: 70mm; }
.cover h1 { border: none; font-size: 30pt; page-break-before: avoid; }
.cover .sub { font-size: 14pt; color: #3c5a78; }
.cover .who { margin-top: 40mm; font-size: 12pt; }
table { border-collapse: collapse; width: 100%; font-size: 9.2pt; page-break-inside: avoid; }
th, td { border: 1px solid #c9d3df; padding: 3px 6px; text-align: left; vertical-align: top; }
th { background: #e1e9f3; }
.toc a { color: #12355b; text-decoration: none; }
.toc li { margin: 2px 0; }
.label { color: #777; font-size: 8pt; text-transform: uppercase; letter-spacing: .05em; }
img.fig { max-width: 48%; margin: 4px; vertical-align: middle; }
.index { column-count: 3; font-size: 8.4pt; font-family: Consolas, monospace; }
"""


def esc(text):
    return html.escape(text, quote=False)


def build_html(api):
    base_namespace = {}
    exec(PRELUDE, base_namespace)
    parts = [f"<!DOCTYPE html><html lang='fr'><head><meta charset='utf-8'>"
             f"<title>Documentation automata_extensions</title><style>{CSS}</style></head><body>"]
    # cover
    parts.append(
        "<div class='cover'><h1>automata_extensions</h1>"
        "<div class='sub'>Extension pédagogique d'automata-lib 9.2.0<br>"
        "Documentation de référence exhaustive</div>"
        f"<div class='who'>Yacine Maati — MAATI_Yacine<br>L2 Informatique, Université Grenoble Alpes"
        f"<br>{date.today().strftime('%d/%m/%Y')}</div></div>")
    # table of contents
    parts.append("<h1 id='sommaire'>Sommaire</h1><ol class='toc'>")
    parts.append("<li><a href='#intro'>Présentation, installation, conventions</a></li>")
    for i, (title, _, entries) in enumerate(SECTIONS, start=1):
        parts.append(f"<li><a href='#s{i}'>{esc(title)}</a> ({len(entries)} entrées)</li>")
    parts.append("<li><a href='#index'>Index alphabétique</a></li></ol>")
    parts.append(INTRO_HTML.replace("{PRELUDE}", esc(PRELUDE)))

    documented = set()
    failures = []
    index = []
    count = 0
    for i, (title, intro, entries) in enumerate(SECTIONS, start=1):
        parts.append(f"<h1 id='s{i}'>{i}. {esc(title)}</h1><p class='intro'>{intro}</p>")
        for key, description, example in entries:
            if key not in api:
                failures.append(f"unknown key {key!r}")
                continue
            documented.add(key)
            obj = api[key]
            count += 1
            anchor = re.sub(r"[^A-Za-z0-9]", "_", key)
            index.append((key.split(":")[-1], anchor))
            try:
                output = run_example(example, base_namespace)
            except Exception:
                failures.append(f"{key}: example failed\n{traceback.format_exc()}")
                output = "ERREUR"
            cx = complexity_of(obj.fget if isinstance(obj, property) else obj)
            heading = key.split(":")[-1]
            parts.append(f"<div class='entry' id='{anchor}'><h2>{esc(heading)}</h2>")
            parts.append(f"<div class='sig'>{esc(signature_of(key, obj))}</div>")
            parts.append(f"<p>{description}</p>")
            if cx:
                parts.append(f"<p class='cx'><b>Complexité :</b> {esc(cx)}</p>")
            parts.append(f"<div class='label'>Exemple</div><pre class='code'>{esc(example)}</pre>")
            if output:
                parts.append(f"<div class='label'>Sortie</div><pre class='out'>{esc(output)}</pre>")
            parts.append("</div>")

    missing = sorted(k for k in api if k not in documented
                     and not is_inherited_documentation(k, documented, api))
    parts.append("<h1 id='index'>Index alphabétique</h1><div class='index'>")
    for name, anchor in sorted(index, key=lambda x: x[0].lower()):
        parts.append(f"<a href='#{anchor}'>{esc(name)}</a><br>")
    parts.append("</div></body></html>")
    return "".join(parts), count, missing, failures


INTRO_HTML = """
<h1 id='intro'>Présentation, installation, conventions</h1>
<h3>Objet du document</h3>
<p>Ce document recense <b>toutes</b> les classes, méthodes et fonctions publiques développées dans
<code>automata_extensions</code>. Pour chacune : sa signature, son rôle, sa complexité en temps
(quand elle est pertinente), un <b>exemple minimal à copier-coller</b> et la <b>sortie réelle</b>
obtenue en l'exécutant : les exemples sont exécutés à la génération du document, qui ne peut donc
pas diverger du code. La génération échoue si un élément public n'est pas documenté.</p>
<h3>Installation</h3>
<table><tr><th>Outil</th><th>Version</th></tr>
<tr><td>Python</td><td>≥ 3.9 (développé et testé avec 3.14)</td></tr>
<tr><td>automata-lib</td><td>9.2.0 (imposée)</td></tr>
<tr><td>graphviz (paquet Python) et Graphviz (logiciel)</td><td>≥ 0.20 ; le logiciel n'est nécessaire que pour SVG/PNG/PDF</td></tr></table>
<pre class='code'>pip install -r requirements.txt
pip install -e .
python -m pytest          # 467 tests (tests unitaires + exemples des docstrings)</pre>
<h3>Architecture</h3>
<p>Les algorithmes sont répartis en <b>mixins</b> par domaine (sans <code>__init__</code> ni état,
nommés <code>XxxMixin</code>, placés avant la classe principale) et écrits une seule fois au niveau
<code>FA</code> grâce à la vue normalisée de <code>CoreMixin</code> :</p>
<pre class='code'>class ExtendedFA(AccessibilityMixin, SCCMixin, SimulationMixin, TransformationMixin,
                 MinimizationMixin, RelationsMixin, LanguageOperationsMixin, ConversionsMixin,
                 GrammaireMixin, AlgebraMixin, WordsMixin, VisualisationMixin, AnimationMixin,
                 TraversalMixin, CoreMixin, FA)
class ExtendedDFA(ExtendedFA, DFA)      class ExtendedNFA(ExtendedFA, NFA)
class ExtendedGNFA(ExtendedFA, GNFA)</pre>
<p><b>Immuabilité</b> : aucune méthode ne modifie l'automate ; chaque transformation renvoie un
nouvel automate, ce qui permet de chaîner les appels :
<code>dfa.trim().minimize().to_regex_elimination()</code>.
<b>Noms</b> : une méthode qui n'a pas le même sens qu'une méthode d'automata-lib reçoit un autre
nom (<code>product</code>, <code>epsilon_union</code>, <code>left_quotient_word</code>...) pour ne pas
casser la bibliothèque d'origine.</p>
<h3>Correspondance avec les 62 points du sujet</h3>
<table>
<tr><th>Points</th><th>Section</th></tr>
<tr><td>1–2, 17–18</td><td>TraversalMixin</td></tr>
<tr><td>3–9, 19</td><td>AccessibilityMixin</td></tr>
<tr><td>10–14</td><td>SCCMixin</td></tr>
<tr><td>15–16</td><td>SimulationMixin, WordsMixin</td></tr>
<tr><td>20–22, 33–38, 52</td><td>TransformationMixin, CoreMixin (ε-fermeture)</td></tr>
<tr><td>23–26, 42–44</td><td>RelationsMixin</td></tr>
<tr><td>27–28, 45–48</td><td>LanguageOperationsMixin</td></tr>
<tr><td>29–32</td><td>MinimizationMixin</td></tr>
<tr><td>39, 53–54</td><td>ConversionsMixin</td></tr>
<tr><td>40–41</td><td>VisualisationMixin, AnimationMixin</td></tr>
<tr><td>49–51</td><td>Expressions régulières</td></tr>
<tr><td>55–56</td><td>GrammaireMixin, Grammaires</td></tr>
<tr><td>57–58</td><td>Équations et lemme d'Arden</td></tr>
<tr><td>59–62</td><td>AlgebraMixin</td></tr></table>
<h3>Les deux automates des exemples</h3>
<p>Comme dans la documentation de référence du cours, la plupart des exemples utilisent deux
automates, <code>d</code> et <code>n</code>, définis par le bloc suivant (à exécuter une fois avant
de copier les exemples) :</p>
<pre class='code'>{PRELUDE}</pre>
<p><img class='fig' src='images/d.svg' alt='d'> <img class='fig' src='images/n.svg' alt='n'></p>
<p><i>À gauche</i> : <code>d</code>, les mots dont le nombre de a est multiple de 3.
<i>À droite</i> : <code>n</code>, un NFA avec une ε-transition de p vers r.</p>
<h3>Crédits et licence</h3>
<p>automata-lib : © 2016-2025 Caleb Evans et contributeurs, licence MIT,
https://github.com/caleb531/automata. automata_extensions : © 2026 Yacine Maati, licence MIT.</p>
"""


def find_browser():
    candidates = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    ]
    for name in ("msedge", "google-chrome", "chromium", "chromium-browser", "chrome"):
        path = shutil.which(name)
        if path:
            candidates.insert(0, path)
    return next((c for c in candidates if Path(c).exists()), None)


API = {}


def main():
    global API
    warnings.simplefilter("ignore")
    API = public_api()
    text, count, missing, failures = build_html(API)
    OUTPUT_HTML.write_text(text, encoding="utf-8")
    print(f"{count} entries written to {OUTPUT_HTML.name}")
    if failures:
        print("\n".join(failures))
        sys.exit(1)
    if missing:
        print("Undocumented public items:", *missing, sep="\n  ")
        sys.exit(1)
    browser = find_browser()
    if browser is None:
        print("No Chromium browser found: open the HTML file and print it to PDF.")
        return
    # isolated profile, so that printing works even if the browser is already open
    profile = tempfile.mkdtemp(prefix="doc-browser-")
    if OUTPUT_PDF.exists():
        OUTPUT_PDF.unlink()
    subprocess.run([browser, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                    f"--user-data-dir={profile}", f"--print-to-pdf={OUTPUT_PDF}",
                    OUTPUT_HTML.as_uri()], capture_output=True, timeout=180)
    for _ in range(120):  # the launcher may return before the PDF is written
        if OUTPUT_PDF.exists() and OUTPUT_PDF.stat().st_size > 0:
            break
        time.sleep(0.5)
    time.sleep(1)
    shutil.rmtree(profile, ignore_errors=True)
    print(f"PDF written: {OUTPUT_PDF.name} ({OUTPUT_PDF.stat().st_size // 1024} KiB)")


if __name__ == "__main__":
    main()
