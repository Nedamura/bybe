"""Tests for the notes' reading version and the Notes reader (DEC-041).

The reading version arranges a concept's exact text for studying (headings, paragraphs, lists,
code). It is built from how the PDF looked, and kept only if it holds exactly the same words.
"""

import io

import pymupdf
from conftest import sign_up_and_in

from bybe.extensions import db
from bybe.importing.pdf_extractor import LineStyle, PdfExtractor
from bybe.importing.reading import clean_reading, reading_blocks, same_words
from bybe.models import Concept, StudyModule

HEADING = LineStyle("heading", level=2)
BULLET = LineStyle("bullet", level=1)
NESTED = LineStyle("bullet", level=2)
CODE = LineStyle("code")
WRAPPED = LineStyle("text", starts_block=False)  # a line the PDF wrapped from the one before


# ---------------------------------------------------------------- building the reading version


def test_wrapped_lines_become_one_paragraph_and_headings_stand_alone():
    content = "Stacks\nA stack keeps items in a pile, and the last one\nadded is the first one out."
    styles = {"Stacks": HEADING, "added is the first one out.": WRAPPED}

    assert reading_blocks(content, styles) == [
        {"type": "heading", "level": 2, "text": "Stacks"},
        {"type": "paragraph", "text": "A stack keeps items in a pile, and the last one added is the first one out."},
    ]


def test_bullets_become_a_list_with_wrapped_items_and_nesting():
    content = "• Push adds an item\nto the top.\n• Pop removes it.\n◦ Only from the top."
    styles = {
        "• Push adds an item": BULLET,
        "to the top.": WRAPPED,
        "• Pop removes it.": BULLET,
        "◦ Only from the top.": NESTED,
    }

    assert reading_blocks(content, styles) == [{
        "type": "list",
        "items": [
            {"text": "Push adds an item to the top.", "level": 1},  # the bullet is the list's
            {"text": "Pop removes it.", "level": 1},
            {"text": "Only from the top.", "level": 2},
        ],
    }]


def test_code_keeps_its_lines_and_indentation():
    content = "def push(item):\n    stack.append(item)"
    styles = {"def push(item):": CODE, "stack.append(item)": CODE}

    assert reading_blocks(content, styles) == [
        {"type": "code", "text": "def push(item):\n    stack.append(item)"}
    ]


def test_a_blank_line_ends_a_paragraph():
    content = "First page ends here\n\nnext page starts here"
    styles = {"next page starts here": WRAPPED}

    blocks = reading_blocks(content, styles)

    assert [block["text"] for block in blocks] == ["First page ends here", "next page starts here"]


def test_a_word_broken_with_a_hyphen_is_joined():
    content = "Normalisation removes redun-\ndant data."
    blocks = reading_blocks(content, {"dant data.": WRAPPED})

    assert blocks == [{"type": "paragraph", "text": "Normalisation removes redun-dant data."}]
    assert same_words(blocks, content)


# ---------------------------------------------------------------- the words never change


def test_same_words_catches_any_change():
    content = "A primary key identifies each row."
    blocks = [{"type": "paragraph", "text": "A primary key identifies each row."}]

    assert same_words(blocks, content)
    assert not same_words([{"type": "paragraph", "text": "A primary key names each row."}], content)
    assert not same_words([{"type": "paragraph", "text": "A primary key"}], content)  # dropped words
    assert not same_words(blocks + [{"type": "paragraph", "text": "Extra."}], content)


def test_clean_reading_keeps_only_valid_blocks_with_the_same_words():
    content = "Keys\nA key names a row."
    good = [
        {"type": "heading", "level": 2, "text": "Keys", "onclick": "x"},  # extra fields dropped
        {"type": "paragraph", "text": "A key names a row."},
    ]

    assert clean_reading(good, content) == [
        {"type": "heading", "level": 2, "text": "Keys"},
        {"type": "paragraph", "text": "A key names a row."},
    ]
    assert clean_reading([{"type": "paragraph", "text": "Something else."}], content) is None
    assert clean_reading([{"type": "script", "text": "Keys A key names a row."}], content) is None
    assert clean_reading("not a list", content) is None
    assert clean_reading(None, content) is None


# ---------------------------------------------------------------- reading a real PDF


def styled_pdf():
    document = pymupdf.open()
    page = document.new_page()
    page.insert_text((72, 80), "Stacks", fontsize=24, fontname="hebo")
    page.insert_text((72, 120), "A stack keeps items in a pile where the last one added", fontsize=11)
    page.insert_text((72, 134), "is the first one taken out again by the program.", fontsize=11)
    page.insert_text((72, 170), "- Push adds an item to the top", fontsize=11)
    page.insert_text((72, 184), "- Pop removes the top item", fontsize=11)
    page.insert_text((72, 220), "stack.append(item)", fontsize=11, fontname="cour")
    data = document.tobytes()
    document.close()
    return data


def test_the_extractor_records_how_each_line_looked():
    result = PdfExtractor(max_bytes=10_000_000, max_pages=50).extract(styled_pdf())
    styles = result.line_styles

    assert styles["Stacks"].kind == "heading"
    assert styles["- Push adds an item to the top"].kind == "bullet"
    assert styles["stack.append(item)"].kind == "code"
    assert styles["A stack keeps items in a pile where the last one added"].kind == "text"

    blocks = reading_blocks(result.text, styles)
    assert blocks[0] == {"type": "heading", "level": 2, "text": "Stacks"}
    assert {"type": "code", "text": "stack.append(item)"} in blocks
    assert any(block["type"] == "list" and len(block["items"]) == 2 for block in blocks)
    assert same_words(blocks, result.text)  # nothing added, dropped, or changed


# ---------------------------------------------------------------- saving and the Notes reader


def save(client, concepts, content):
    return client.post(
        "/api/modules", json={"title": "Data structures", "content": content, "concepts": concepts}
    )


def test_a_saved_concept_keeps_a_matching_reading_version_only(client):
    content = "Stacks\nA stack is a pile."
    reading = [{"type": "heading", "level": 2, "text": "Stacks"},
               {"type": "paragraph", "text": "A stack is a pile."}]
    changed = [{"type": "paragraph", "text": "A stack is a queue."}]

    save(client, [{"title": "Stacks", "content": content, "key_terms": [], "reading": reading},
                  {"title": "Piles", "content": content, "key_terms": [], "reading": changed}],
         content + "\n\n" + content)

    stacks, piles = db.session.scalars(db.select(Concept).order_by(Concept.position)).all()
    assert stacks.reading == reading
    assert piles.reading is None  # its words didn't match: shown as plain text


def make_module(user, concepts):
    module = StudyModule(user_id=user.id, title="Data structures", content="Notes.")
    for position, (title, content, reading, terms) in enumerate(concepts, start=1):
        module.concepts.append(Concept(position=position, title=title, content=content,
                                       reading=reading, key_terms=terms))
    db.session.add(module)
    db.session.commit()
    return module


def test_the_notes_reader_shows_the_reading_version_with_topics_marked(client):
    module = make_module(client.user, [(
        "Stacks",
        "Stacks\nA stack is a pile.\n• Push adds\ndef push(): pass",
        [
            {"type": "heading", "level": 2, "text": "Stacks"},
            {"type": "paragraph", "text": "A stack is a pile."},
            {"type": "list", "items": [{"text": "Push adds", "level": 1}]},
            {"type": "code", "text": "def push(): pass"},
        ],
        ["push"],
    )])

    page = client.get(f"/library/{module.id}/notes").get_data(as_text=True)

    assert '<h3 class="note__heading note__heading--2">Stacks</h3>' in page
    assert "<p>A stack is a pile.</p>" in page
    assert '<mark class="topic-mark">Push</mark> adds' in page  # the topic, any case
    assert '<pre class="note__code"><code>def push(): pass</code></pre>' in page
    assert f'href="#concept-{module.concepts[0].id}"' in page  # in the contents


def test_plain_notes_are_shown_as_paragraphs_and_escaped(client):
    module = make_module(client.user, [(
        "Queues", "A queue is a line.\n\n<script>alert(1)</script> is not run.", None, []
    )])

    page = client.get(f"/library/{module.id}/notes").get_data(as_text=True)

    assert '<p class="note__plain">A queue is a line.</p>' in page
    assert "<script>alert(1)</script>" not in page
    assert "&lt;script&gt;alert(1)&lt;/script&gt; is not run." in page


def test_other_students_notes_stay_hidden(client, app):
    module = make_module(client.user, [("Stacks", "A stack is a pile.", None, [])])
    other = sign_up_and_in(app, "someone_else")

    assert other.get(f"/library/{module.id}/notes").status_code == 404


def test_the_module_page_links_to_the_notes(client):
    module = make_module(client.user, [("Stacks", "A stack is a pile.", None, [])])

    page = client.get(f"/library/{module.id}").get_data(as_text=True)

    assert f'href="/library/{module.id}/notes"' in page


HANDOUT = """
<h1>Creating and Using Objects</h1>
<p>Once a class is defined, you can create objects and interact with them using a consistent,
readable syntax. This is where the blueprint becomes reality, and every object you make keeps
its own data.</p>
<h2>Instantiation</h2>
<p>Create an object by calling the class name like a function. Python runs the init method
automatically and passes the new object in as self.</p>
<pre>class Dog:
    def __init__(self, name):
        self.name = name</pre>
<h2>Accessing Attributes</h2>
<ul>
<li>Read an object's data using dot notation, for example my_dog.name returns the name that
was stored when the object was created.</li>
<li>Invoke behaviour using the same dot notation; Python passes the object as self.</li>
</ul>
"""


def handout_pdf():
    """A handout made from HTML with real fonts: headings, wrapped paragraphs, bullets, code."""
    buffer = io.BytesIO()
    story = pymupdf.Story(html=HANDOUT, user_css="body {font-size: 11pt;} pre {font-family: monospace;}")
    writer = pymupdf.DocumentWriter(buffer)
    more = True
    while more:
        device = writer.begin_page(pymupdf.paper_rect("a4"))
        more, _ = story.place(pymupdf.paper_rect("a4") + (60, 60, -60, -60))
        story.draw(device)
        writer.end_page()
    writer.close()
    return buffer.getvalue()


def test_a_pdf_import_keeps_its_reading_version_from_analyze_to_save(client):
    upload = {"file": (io.BytesIO(handout_pdf()), "objects.pdf")}
    preview = client.post(
        "/api/modules/analyze", data=upload, content_type="multipart/form-data"
    ).get_json()
    concepts = [
        {key: concept[key] for key in ("title", "content", "key_terms", "reading")}
        for concept in preview["concepts"]
    ]

    client.post("/api/modules", json={
        "title": "Objects", "content": preview["text"], "subject_area": preview["subject_area"],
        "concepts": concepts,
    })

    reading = db.session.scalars(db.select(Concept)).first().reading
    kinds = [block["type"] for block in reading]
    assert {"heading", "paragraph", "list", "code"} <= set(kinds)
    code = next(block for block in reading if block["type"] == "code")
    assert "\n    def __init__(self, name):" in code["text"]  # indentation kept


def test_topics_are_marked_from_the_start_of_a_word_and_escaped():
    from bybe.routes.pages import highlight_terms

    marked = str(highlight_terms("A monkey has a key, and Keys <b>open</b> doors.", ["key"]))

    assert "mon<mark" not in marked  # not inside "monkey"
    assert '<mark class="topic-mark">key</mark>,' in marked
    assert '<mark class="topic-mark">Key</mark>s' in marked  # any case, and "keys"
    assert "&lt;b&gt;open&lt;/b&gt;" in marked  # the notes' text is escaped
