# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["reportlab==4.5.1"]
# ///
"""Generate original, fictional PDFs and matching study notes for local practice."""

from pathlib import Path
import sys
import tempfile
import json
import hashlib
from reportlab.pdfgen import canvas
from reportlab.pdfbase.pdfmetrics import stringWidth
from library import init, store, run_tool, private

# Each line contains an original sentence, a reading cue, a phrase and its gloss.
SAMPLES = [
    (
        "memory",
        "How sleep shapes the memory of new words",
        "Language & Sleep",
        "Memory,Sleep,Learning",
        "4.2",
        [
            "Learning a new word takes more than a single encounter.|The whole phrase “Learning a new word” is the subject of “takes”.|a single encounter|one meeting or experience|takes|requires",
            "Even after a lesson ends, the brain keeps working on what we heard.|“Even after” emphasizes that an activity continues beyond the lesson.|keeps working on|continues to process|what we heard|the sounds we listened to",
            "Although we may hear a word only once, we can sometimes recognize it the next morning.|“Although” sets up a contrast. The main clause starts with “we can”.|only once|just one time|recognize|know something you have heard before",
            "How could we test whether sleep makes a difference?|“Whether” introduces the question that the experiment would test.|makes a difference|changes the outcome",
            "Imagine two groups of listeners learning the same words.|The verb “imagine” invites you to consider a possible study.|listeners|people who hear the words",
            "One group listens in the morning and returns in the evening.|“Listens” and “returns” share a subject.|returns|comes back",
            "The other group sleeps between the two sessions.|“Between” places sleep in the interval separating the sessions.|sessions|periods of study",
            "Both groups wait twelve hours before they take the same test.|“Before” tells us when the test occurs.|take the same test|answer identical questions",
            "Time of day could also affect the results.|“Could” marks a possibility, not a finding.|affect|influence",
        ],
    ),
    (
        "speech",
        "Listening to speech in a noisy room",
        "Sound & Cognition",
        "Speech,Attention",
        "3.6",
        [
            "Imagine listening to a friend in a busy cafe.|“Listening” follows the verb “imagine”.|busy|full of activity",
            "Several conversations compete for your attention.|“Several” tells us that more than one conversation is happening.|compete for|try to get the same thing",
            "How do you pick out one voice among so many?|“Pick out” works as a single verb.|pick out|identify",
        ],
    ),
    (
        "birds",
        "Why some birds change their songs in cities",
        "Urban Field Notes",
        "Birdsong,Ecology",
        "5.1",
        [
            "Traffic can mask the low notes of a song.|“Can” introduces a possible effect of traffic.|mask|make difficult to hear",
            "A bird might sing at a higher pitch to be heard.|“To be heard” gives a possible reason for singing differently.|pitch|how high or low a sound is",
            "What else might explain the change?|“What else” asks about other possible causes.|explain|give a reason for",
        ],
    ),
]


def generate(work, title, journal, passages):
    path = work / "example.pdf"
    pdf = canvas.Canvas(str(path), pagesize=(595, 842), invariant=True)
    pdf.setTitle(title)
    pdf.setAuthor("Paper Listen demo")

    def draw(y, text, size, face="Helvetica-Bold", color="#00695c"):
        pdf.setFillColor(color)
        pdf.setFont(face, size)
        pdf.drawString(39, 842 - y, text)

    draw(36, "PAPER LISTEN     /     " + journal.upper(), 10)
    pdf.setStrokeColor("#00695c")
    pdf.line(39, 794, 556, 794)
    draw(86, title, 24, "Times-Bold", "#132827")
    draw(110, "Original teaching example    /    Fictional study", 11, "Helvetica")
    rows, notes = [], []
    y = 126
    for i, line in enumerate(passages):
        if i in (0, 4, 8):
            section = {0: "Abstract", 4: "Study design", 8: "Interpretation"}[i]
            y += 29
            draw(y, section, 16)
            y += 26
        sentence, note = line.split("|", 1)
        lines = [""]
        for word in sentence.split():
            text = (lines[-1] + " " + word).strip()
            if stringWidth(text, "Times-Roman", 15) > 515:
                lines.append(word)
            else:
                lines[-1] = text
        rects = []
        for text in lines:
            draw(y, text, 15, "Times-Roman", "#162625")
            rects.append(
                [1, 39, y - 12, 39 + stringWidth(text, "Times-Roman", 15), y + 3]
            )
            y += 20
        rows.append(dict(t=sentence, s=section, r=rects))
        notes.append(f"{i}|{note}")
        y += 9
    draw(807, "PAPER LISTEN     /     SAMPLE ARTICLE", 9)
    pdf.save()
    (work / "source.sha256").write_text(hashlib.sha256(path.read_bytes()).hexdigest())
    (work / "article.json").write_text(json.dumps(rows))
    (work / "sizes.json").write_text("[[595,842]]")
    (work / "notes").write_text("\n".join(notes))
    return path


if __name__ == "__main__":
    import os

    os.umask(0o077)
    root = private(Path(sys.argv[1]))
    if init(root):
        sys.exit("Choose an empty demo folder.")
    for slug, title, journal, tags, value, passages in reversed(SAMPLES):
        with tempfile.TemporaryDirectory(dir=root) as temp:
            work = Path(temp)
            pdf = generate(work, title, journal, passages)
            voice = "--device-voice" in sys.argv
            if not voice:
                run_tool("speak", work)
            run_tool(
                "library",
                "--root",
                root,
                "add",
                pdf,
                work,
                "--id",
                slug,
                "--title",
                title,
                "--journal",
                journal,
                "--year",
                "2025",
                "--tags",
                tags,
                *(["--device-voice"] if voice else []),
            )
            items = init(root)
            items[0].update(demo=True, impact=dict(value=value, year="2025", source=""))
            store(root, items)
