"""
AnimationMixin: interactive HTML animation of the reading of a word
(§2.3: ``dfa.animate(...)`` « sous forme HTML »).

The page is self-contained (no Internet access needed): one SVG drawing per
step, with the active state(s) in yellow and the transition just taken in
orange, a tape showing the word with the current position, and
« ⏮ ◀ ▶ ⏭ / Play » buttons (keyboard arrows also work). It works for DFAs
and for NFAs (sets of active states, epsilon closures included).
"""

from __future__ import annotations

import html
import json
import os
from pathlib import Path
from typing import Any, Optional, Union

PathLike = Union[str, os.PathLike]

_TEMPLATE = """<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8">
<title>Animation : {title}</title>
<style>
 body {{ font-family: system-ui, sans-serif; margin: 24px; color: #222; }}
 h1 {{ font-size: 20px; margin: 0 0 12px; }}
 .tape {{ display: flex; gap: 4px; margin: 12px 0; }}
 .cell {{ width: 32px; height: 32px; border: 1px solid #888; display: flex;
          align-items: center; justify-content: center; font: 18px monospace; }}
 .cell.read {{ background: #eee; color: #999; }}
 .cell.current {{ background: #ffd54f; border: 2px solid #e65100; }}
 .controls button {{ font-size: 16px; margin-right: 6px; padding: 4px 10px; }}
 #status {{ margin: 10px 0; font-size: 16px; }}
 .accept {{ color: #2e7d32; font-weight: bold; }}
 .reject {{ color: #c62828; font-weight: bold; }}
 #frame svg {{ max-width: 100%; height: auto; }}
</style></head><body>
<h1>Lecture du mot « {title} »</h1>
<div class="controls">
 <button onclick="go(0)">⏮</button><button onclick="go(i-1)">◀</button>
 <button onclick="go(i+1)">▶</button><button onclick="go(frames.length-1)">⏭</button>
 <button onclick="play()">Play</button>
</div>
<div class="tape" id="tape"></div>
<div id="status"></div>
<div id="frame"></div>
<script>
const frames = {frames};
const word = {word};
const labels = {labels};
const accepted = {accepted};
let i = 0, timer = null;
function go(k) {{
  i = Math.max(0, Math.min(frames.length - 1, k));
  document.getElementById('frame').innerHTML = frames[i];
  let tape = '';
  for (let j = 0; j < word.length; j++) {{
    const cls = j < i ? 'cell read' : (j === i ? 'cell current' : 'cell');
    tape += '<div class="' + cls + '">' + word[j] + '</div>';
  }}
  document.getElementById('tape').innerHTML = tape || '<em>mot vide ε</em>';
  let text = 'Étape ' + i + '/' + (frames.length - 1) + ' — état(s) actif(s) : ' + labels[i];
  if (i === frames.length - 1) {{
    text += accepted ? ' — <span class="accept">mot accepté</span>'
                     : ' — <span class="reject">mot rejeté</span>';
  }}
  document.getElementById('status').innerHTML = text;
}}
function play() {{
  if (timer) {{ clearInterval(timer); timer = null; return; }}
  go(0);
  timer = setInterval(() => {{
    if (i >= frames.length - 1) {{ clearInterval(timer); timer = null; }} else go(i + 1);
  }}, 900);
}}
document.addEventListener('keydown', e => {{
  if (e.key === 'ArrowRight') go(i + 1);
  if (e.key === 'ArrowLeft') go(i - 1);
}});
go(0);
</script></body></html>
"""


class AnimationMixin:
    """Step-by-step HTML animation of a run."""

    __slots__ = ()

    def animate(self, word: str, path: Optional[PathLike] = None) -> str:
        """
        Self-contained HTML page animating the reading of ``word``.

        Parameters
        ----------
        word : str
            The word to read.
        path : str or path, optional
            If given, the page is also written to this file (open it in a
            web browser).

        Returns
        -------
        str
            The HTML page (in Jupyter: ``IPython.display.HTML(d.animate(w))``).

        Complexity
        ----------
        O(|w|) Graphviz drawings.
        """
        trace = self.run(word)
        delta = self._delta()
        frames, labels = [], []
        for index, step in enumerate(trace.steps):
            edges = set()
            if index > 0:
                previous = trace.steps[index - 1].states
                for p in previous:
                    for q in delta[p].get(step.symbol, ()):
                        edges.add((p, q))
            frames.append(self.svg(highlight_states=step.states, highlight_edges=edges))
            labels.append(trace._label(step.states))
        page = _TEMPLATE.format(
            title=html.escape(word) if word else "ε",
            frames=json.dumps(frames),
            word=json.dumps(list(word)),
            labels=json.dumps(labels),
            accepted="true" if trace.accepted else "false",
        )
        if path is not None:
            Path(path).write_text(page, encoding="utf-8")
        return page

    def animate_in_notebook(self, word: str) -> Any:
        """Display the animation inside a Jupyter notebook (iframe)."""
        from IPython.display import HTML

        page = html.escape(self.animate(word), quote=True)
        # wrapped in a <div>: IPython warns about HTML that starts with <iframe>
        return HTML(f'<div><iframe srcdoc="{page}" width="100%" height="520" '
                    'style="border:1px solid #ddd"></iframe></div>')
