"""Lino Tries It (DEC-042 item 4, a detour inside the chat by DEC-043): when Lino gets a concept,
he tries it himself on a small example (a table, code, or a flowchart) with one mistake that comes
from a gap in the student's teaching; the student picks the mistake, gets a hint if wrong, and
then sees "Lino tries again" (the fixed version) and "Mistake spotted".

Checks on Gemini's answer (otherwise the try doesn't fit and nothing is shown):
- the format's parts have a sensible size (tables at most 5 columns and 6 rows with matching
  cells, 2 to 12 code lines, 2 to 8 flowchart nodes with arrows between existing nodes)
- the mistake points at one of the parts the student can pick (a statement, a line, or a node)
- the fixed version really changes the mistaken part: the wrong code line is gone, the table's
  highlighted decision row is different, or the wrong node's label or arrows are different
  (Flash-Lite sometimes "fixes" a part that was right; then Lino doesn't try at all)
- Lino's lines, the hint, and the explanation are there
- the student quote is kept only if it is in the student's messages
- the flowchart's Mermaid.js text is built here from the nodes and arrows, never taken from Gemini
  (labels without Mermaid's syntax characters; < > and quotes as Mermaid entity codes)

Picking is not teaching (DEC-042 item 5): it is kept on the LinoTry, and the answer is sent to the
browser only once the mistake is spotted (or shown after MAX_PICKS wrong picks).
"""

import re

from bybe.extensions import db
from bybe.lessons.quotes import quote_found
from bybe.models import LinoTry, iso_utc

MAX_PICKS = 3  # after this many wrong picks, Lino shows the mistake himself
MAX_LINE = 300
# Characters that would break Mermaid's syntax are removed from labels; < > and quotes are kept
# (they matter: "score > 75") and written as Mermaid entity codes in the text (MERMAID_CODES)
UNSAFE_LABEL = re.compile(r"[`\[\]{}|#;]")
MERMAID_CODES = {'"': "#quot;", "<": "#lt;", ">": "#gt;"}


def short(text, limit):
    text = " ".join(str(text).split())
    return text if 0 < len(text) <= limit else None


def clean_table_version(version):
    tables = []
    for table in version.tables[:2]:
        title = short(table.title, 60) or ""
        columns = [short(column, 30) for column in table.columns]
        rows = [[short(cell, 40) or "" for cell in row.cells] for row in table.rows]
        if not 1 <= len(columns) <= 5 or None in columns or not 1 <= len(rows) <= 6:
            return None
        if any(len(row) != len(columns) for row in rows):
            return None
        highlight = table.highlight_row if 0 <= table.highlight_row < len(rows) else -1
        tables.append({"title": title, "columns": columns, "rows": rows, "highlight_row": highlight})
    if not tables:
        return None
    return {"tables": tables, "caption": short(version.caption, 120) or ""}


def clean_code_version(version):
    lines = [line.rstrip()[:80] for line in version.code_lines if line.strip()]
    if not 2 <= len(lines) <= 12:
        return None
    outputs = [
        {"label": short(output.label, 20) or "", "value": short(output.value, 20) or ""}
        for output in version.outputs[:6]
    ]
    return {"code_lines": lines, "outputs": [o for o in outputs if o["value"]]}


def clean_flowchart_version(version):
    ids, nodes = {}, []
    for node in version.nodes:
        label = short(UNSAFE_LABEL.sub("", node.label), 40)
        if label is None or node.id in ids:
            return None
        ids[node.id] = f"n{len(nodes) + 1}"  # our own ids, safe in Mermaid
        nodes.append({"id": ids[node.id], "label": label, "kind": node.kind})
    if not 2 <= len(nodes) <= 8:
        return None
    edges = []
    for edge in version.edges[:12]:
        if edge.source not in ids or edge.target not in ids:
            return None
        label = (short(UNSAFE_LABEL.sub("", edge.label), 10) or "").lower()
        edges.append({"source": ids[edge.source], "target": ids[edge.target], "label": label})
    if not edges:
        return None
    flowchart = {"nodes": nodes, "edges": edges}
    flowchart["mermaid"] = mermaid_text(flowchart)
    return flowchart


CLEANERS = {
    "table": clean_table_version,
    "code": clean_code_version,
    "flowchart": clean_flowchart_version,
}


def mermaid_text(flowchart):
    """The flowchart as Mermaid.js text, left to right, built only from checked labels."""
    lines = ["flowchart LR"]
    for node in flowchart["nodes"]:
        lines.append(f'  {node["id"]}["{mermaid_label(node["label"])}"]:::{node["kind"]}')
    for edge in flowchart["edges"]:
        arrow = f'-->|{mermaid_label(edge["label"])}|' if edge["label"] else "-->"
        lines.append(f'  {edge["source"]} {arrow} {edge["target"]}')
    return "\n".join(lines)


def mermaid_label(label):
    return "".join(MERMAID_CODES.get(character, character) for character in label)


def choices_of(content):
    """The parts the student can pick, in order: statements, code lines, or node labels."""
    if content["format"] == "table":
        return content["statements"]
    if content["format"] == "code":
        return content["first_attempt"]["code_lines"]
    return [node["label"] for node in content["first_attempt"]["nodes"]]


def checked_try(answer, taught):
    """Gemini's TryAnswer as a checked content dict, or None if it doesn't fit or isn't usable."""
    if not answer.fits:
        return None
    clean = CLEANERS[answer.format]
    first, fixed = clean(answer.first_attempt), clean(answer.fixed_attempt)
    lines = {
        name: short(getattr(answer, name), MAX_LINE)
        for name in ("opening", "hint", "fixed_line", "explanation")
    }
    if first is None or fixed is None or None in lines.values():
        return None
    statements = [short(statement, 120) for statement in answer.statements[:4]]
    if answer.format == "table" and (not 2 <= len(statements) <= 4 or None in statements):
        return None
    content = {
        "format": answer.format,
        "first_attempt": first,
        "fixed_attempt": fixed,
        "statements": statements if answer.format == "table" else [],
        "mistake": answer.mistake,
        **lines,
        "student_quote": answer.student_quote.strip()
        if quote_found(answer.student_quote, " ".join(taught))
        else "",
    }
    if not 0 <= answer.mistake < len(choices_of(content)):
        return None
    if not fix_changes_the_mistake(content):
        return None
    return content


def fix_changes_the_mistake(content):
    """True if the fixed version changes the part that was wrong (see the module docstring)."""
    first, fixed, mistake = content["first_attempt"], content["fixed_attempt"], content["mistake"]
    if content["format"] == "code":
        # Indentation counts: moving "    total = 0" out of a loop is a change
        return first["code_lines"][mistake] not in fixed["code_lines"]
    if content["format"] == "table":
        changed = []
        for before, after in zip(first["tables"], fixed["tables"]):
            row = before["highlight_row"]
            if row >= 0:
                changed.append(row >= len(after["rows"]) or before["rows"][row] != after["rows"][row])
        return any(changed)
    node = first["nodes"][mistake]
    after = next((n for n in fixed["nodes"] if n["id"] == node["id"]), None)
    arrows = lambda version: sorted(  # noqa: E731 - the arrows leaving or entering the node
        (e["source"], e["target"], e["label"]) for e in version["edges"]
        if node["id"] in (e["source"], e["target"])
    )
    return after is None or after["label"] != node["label"] or arrows(first) != arrows(fixed)


def start_try(teaching_session, concept, trier, taught, lead, prefer=None):
    """Ask Gemini for Lino's attempt and save it, with the line Lino started the detour with
    (`lead`, for the chat's history). Returns the LinoTry (fits False if no format suits the
    concept or the answer isn't usable). Raises AIServiceUnavailable (nothing saved).

    When Gemini says a format fits but its attempt fails the checks, it is asked once more (at
    most two requests). prefer: a format to use, from the dev options.
    """
    answer = trier.attempt(concept.title, concept.content, taught, prefer)
    content = checked_try(answer, taught)
    if content is None and answer.fits:
        content = checked_try(trier.attempt(concept.title, concept.content, taught, prefer), taught)
    lino_try = LinoTry(
        teaching_session=teaching_session,
        concept=concept,
        fits=content is not None,
        content={**(content or {}), "lead": lead},
    )
    db.session.add(lino_try)
    db.session.commit()
    return lino_try


def pick(lino_try, choice):
    """The student picks the part they think is Lino's mistake. Returns True if right. After
    MAX_PICKS wrong picks the try is solved too (Lino shows the mistake)."""
    right = choice == lino_try.content["mistake"]
    lino_try.picks = [*lino_try.picks, choice]
    if right or len(lino_try.picks) >= MAX_PICKS:
        lino_try.solved = True
    db.session.commit()
    return right


def try_to_dict(lino_try):
    """What the browser may see: the attempt and the picks; the hint after a wrong pick; the
    mistake, the fixed version, and the explanation only once solved."""
    content = lino_try.content or {}
    data = {
        "id": lino_try.id,
        "concept_id": lino_try.concept_id,
        "created_at": iso_utc(lino_try.created_at),
        "fits": lino_try.fits,
        "skipped": lino_try.skipped,
        "solved": lino_try.solved,
        "picks": lino_try.picks,
        "lead": content.get("lead", ""),
    }
    if not lino_try.fits:
        return data
    data.update(
        {
            "format": content["format"],
            "opening": content["opening"],
            "first_attempt": content["first_attempt"],
            "statements": content["statements"],
            "choices": choices_of(content),
            "hint": content["hint"] if lino_try.picks else "",
        }
    )
    if lino_try.solved:
        data.update(
            {
                "mistake": content["mistake"],
                "spotted": content["mistake"] in lino_try.picks,
                "fixed_attempt": content["fixed_attempt"],
                "fixed_line": content["fixed_line"],
                "explanation": content["explanation"],
                "student_quote": content["student_quote"],
            }
        )
    return data
