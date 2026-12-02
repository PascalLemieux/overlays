"""The series at a glance: the bio, the list of posts, the notebook header and its text.

Every notebook opens with the same header cell. It is generated here, so the
bio, the links and the table of posts are written once. After editing this
file, run ``python tools/stamp_headers.py`` to refresh the first cell of every
notebook.

``Text`` keeps the sentences of a notebook that quote its results in step with
the tables: the numbers are filled in when the notebook runs.
"""

from __future__ import annotations

import html
import re
from pathlib import Path

TEXT = Path(__file__).resolve().parents[2] / "notebooks" / "text"
POSTS_DIR = Path(__file__).resolve().parents[2] / "posts"
LINKEDIN_LIMIT = 3000      # characters in one LinkedIn post

SERIES = "Overlays on crypto perpetuals"
LINKEDIN = "https://linkedin.com/in/pascal-lemieux"
GITHUB = "https://github.com/PascalLemieux/overlays"

BIO = (
    "Pascal Lemieux is a quant with 15+ years across J.P. Morgan, RBC, Société Générale and "
    "First Abu Dhabi Bank, spanning structured products, derivatives pricing and volatility "
    "modelling. He now focuses on digital-asset derivatives: crypto options, volatility surfaces "
    "and hedging, including deep reinforcement learning for hedging and execution, work he began "
    "as co-founder of Affresco. M.Sc. Financial Mathematics, Bayes Business School."
)

PITCH = (
    "This series builds drawdown-controlled overlays on Binance perpetual futures, a rolling CPPI "
    "and a rolling option-based portfolio insurance, and tests them on market data net of fees, "
    "slippage and funding. Parameters come from measured market behaviour, not from a grid search, "
    "and every result is reproducible from the code in this repo. Every post asks the same question "
    "of a different design choice: **what does the protection cost, and what does it buy?**"
)

# (number, title, notebook stem or None when the notebook is not built yet)
POSTS: list[tuple[int, str, str | None]] = [
    (1, "A CPPI that never gets cash-locked", "01_rolling_cppi"),
    (2, "What it costs and what it protects", "02_costs_and_protection"),
    (3, "Financing the exposure", "03_financing"),
    (4, "Two clocks", "04_two_clocks"),
    (5, "Protecting a basket", "05_basket"),
    (6, "Regime features", "06_regime_features"),
    (7, "The RL agent on CPPI", "07_rl_agent"),
    (8, "OBPI: classical models and an agent on top", None),
    (9, "Memory, architectures and overfitting", None),
]


def header_markdown(number: int, built: set[str] | None = None) -> str:
    """Markdown for the first cell of notebook ``number``.

    ``built`` is the set of notebook stems that exist, so only those are linked.
    """
    title = next(t for n, t, _ in POSTS if n == number)
    rows = []
    for n, t, stem in POSTS:
        if n == number:
            rows.append(f"| **{n}** | **{t}** |")
        elif stem and (built is None or stem in built):
            rows.append(f"| {n} | [{t}]({stem}.ipynb) |")
        else:
            rows.append(f"| {n} | {t} |")
    return "\n".join([
        f"# {title}",
        "",
        f"**{SERIES}, post {number} of {len(POSTS)}**",
        "",
        f"> {BIO}",
        ">",
        f"> [LinkedIn]({LINKEDIN}) · [GitHub]({GITHUB}) · [The series]({GITHUB}#the-series)",
        "",
        PITCH,
        "",
        "| # | Post |",
        "|:-:|------|",
        *rows,
    ])


def footer_markdown() -> str:
    """Closing line shared by every notebook."""
    return (
        "---\n\n"
        f"*Code, data loaders and figures: [github.com/PascalLemieux/overlays]({GITHUB}). "
        f"Comments and corrections welcome on [LinkedIn]({LINKEDIN}).*"
    )


# --------------------------------------------------------------------------
# Text that quotes results
# --------------------------------------------------------------------------

def _inline(text: str) -> str:
    """Bold, italics, code and links of one line of Markdown, as HTML."""
    text = html.escape(text, quote=False)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    text = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", r'<a href="\2">\1</a>', text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    return re.sub(r"(?<![*\w])\*(?!\s)(.+?)(?<!\s)\*(?![*\w])", r"<em>\1</em>", text)


def markdown_to_html(text: str) -> str:
    """HTML for the small subset of Markdown the passages use: paragraphs, lists, emphasis."""
    out = []
    for chunk in re.split(r"\n\s*\n", text.strip()):
        lines = [line.strip() for line in chunk.strip().splitlines()]
        for tag, pattern in (("ul", r"[-*] +"), ("ol", r"\d+\. +")):
            if all(re.match(pattern, line) for line in lines):
                items = "".join(f"<li>{_inline(re.sub('^' + pattern, '', line))}</li>" for line in lines)
                first = re.match(r"\d+", lines[0])
                start = f' start="{first.group()}"' if tag == "ol" and first and first.group() != "1" else ""
                out.append(f"<{tag}{start}>{items}</{tag}>")
                break
        else:
            out.append(f"<p>{_inline(' '.join(lines))}</p>")
    return "\n".join(out)


class Passage:
    """A piece of text shown as the output of a code cell, readable in any viewer."""

    def __init__(self, text: str):
        self.text = text.strip()

    def _repr_mimebundle_(self, include=None, exclude=None) -> dict:
        return {"text/html": markdown_to_html(self.text), "text/markdown": self.text, "text/plain": self.text}

    def __repr__(self) -> str:
        return self.text


class Text:
    """The passages of a notebook that quote its results.

    They are kept in ``notebooks/text/<stem>.md``, one block under each
    ``## key`` line, with ``{name}`` wherever a number goes. The notebook hands
    over the numbers it has just computed and shows the block:
    ``text.say("key", name=value)``. A field can reach into a table, as in
    ``{error[1h]:.0f}`` for a pandas Series called ``error``. No number is typed
    in a sentence, and a block that asks for one the notebook has not given
    stops the run.
    """

    def __init__(self, stem: str):
        self.path = TEXT / f"{stem}.md"
        parts = re.split(r"(?m)^## +(\w+) *$", self.path.read_text())
        self.blocks = {key: body.strip() for key, body in zip(parts[1::2], parts[2::2])}
        self.facts: dict = {}
        self.used: set[str] = set()
        self._pending: dict = {}

    def render(self, key: str, **facts) -> str:
        """The block ``key`` with every number filled in. New ``facts`` are kept for later blocks."""
        self.facts.update(facts)
        if key not in self.blocks:
            raise KeyError(f"no block '## {key}' in {self.path.name}")
        try:
            filled = self.blocks[key].format(**self.facts)
        except (KeyError, IndexError) as missing:
            raise KeyError(f"block '{key}' of {self.path.name} needs {missing}, which the notebook has not given") from None
        self.used.add(key)
        return filled

    def say(self, key: str, **facts) -> None:
        """Show the block ``key`` under the current cell."""
        from IPython.display import display
        display(Passage(self.render(key, **facts)))

    def later(self, key: str, note: str = "*Filled in from the tables below once the notebook has run.*") -> None:
        """Reserve the place of a block that needs results computed further down, such as the claim."""
        from IPython.display import display
        self._pending[key] = display(Passage(note), display_id=True)

    def fill(self, key: str, **facts) -> None:
        """Write a block into the place reserved by ``later``."""
        self._pending.pop(key).update(Passage(self.render(key, **facts)))

    def write_post(self, key: str, name: str, **facts) -> None:
        """Write the post draft ``posts/<name>`` from the block ``key`` and report its length.

        The draft opens with a title line and closes, after a rule, with the list
        of images to attach. What sits in between is the post, and it has to fit
        in one LinkedIn post.
        """
        draft = self.render(key, **facts)
        post = draft.split("\n---\n")[0].split("\n", 1)[1].strip()
        if len(post) > LINKEDIN_LIMIT:
            raise ValueError(f"{name}: the post is {len(post):,} characters long, over the limit of {LINKEDIN_LIMIT:,}")
        (POSTS_DIR / name).write_text(draft + "\n")
        print(f"posts/{name} written from the numbers above: {len(post):,} characters, limit {LINKEDIN_LIMIT:,}")

    def unused(self) -> list[str]:
        """Blocks of the text file that the notebook never showed."""
        return sorted(set(self.blocks) - self.used)
