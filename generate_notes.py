from pathlib import Path

# ---------- CONFIG ----------

# Strings and frets we want to cover
STRINGS = [2, 3, 4]
FRETS = list(range(5, 16))  # 5..15 inclusive

# Duration types and their numeric durations (with divisions=4)
DIVISIONS = 4
DURATIONS = {
    "16th": 1,   # 1/4 of a beat
    "eighth": 2, # 1/2 beat
    "quarter": 4 # 1 beat
}

# Map duration type to a short code for filenames
DUR_CODES = {"16th": "16", "eighth": "8", "quarter": "4"}

# Open-string MIDI pitches for standard tuning, matching your MusicXML staff-tuning
# (we only need strings 2, 3, 4 here)
OPEN_MIDI = {
    1: 52,  # E3
    2: 57,  # A3
    3: 62,  # D4
    4: 67,  # G4
    5: 71,  # B4
    6: 76   # E5
}

# Pitch classes: index = midi % 12 → (step, alter)
# alter = 0 (natural), 1 (sharp). Flats are not used here.
PITCH_CLASSES = [
    ("C", 0),  # 0
    ("C", 1),  # 1  -> C#
    ("D", 0),  # 2
    ("D", 1),  # 3  -> D#
    ("E", 0),  # 4
    ("F", 0),  # 5
    ("F", 1),  # 6  -> F#
    ("G", 0),  # 7
    ("G", 1),  # 8  -> G#
    ("A", 0),  # 9
    ("A", 1),  # 10 -> A#
    ("B", 0)   # 11
]

# ---------- TEMPLATES ----------

TEMPLATE_HEADER = """<!DOCTYPE score-partwise PUBLIC "-//Recordare//DTD MusicXML 1.0 Partwise//EN" "/musicxml/partwise.dtd">
<score-partwise>
\t<work/>
\t<identification><encoding><software>Guitar Pro 5</software>
\t\t\t<encoding-description>MusicXML 1.0</encoding-description>
\t\t</encoding>
\t\t<miscellaneous/>
\t</identification>
\t<part-list><score-part id="P1"><part-name>Pista 1</part-name>
\t\t\t<score-instrument id="P1-I1"><instrument-name/>
\t\t\t</score-instrument>
\t\t\t<midi-instrument id="P1-I1"><midi-channel>1</midi-channel>
\t\t\t\t<midi-program>25</midi-program>
\t\t\t</midi-instrument>
\t\t</score-part>
\t</part-list>
\t<part id="P1">
\t\t
\t<measure number="1">
\t\t\t<attributes><divisions>4</divisions>
\t\t\t\t<key><fifths>0</fifths>
\t\t\t\t\t<mode>major</mode>
\t\t\t\t</key>
\t\t\t\t<time><beats>4</beats>
\t\t\t\t\t<beat-type>4</beat-type>
\t\t\t\t</time>
\t\t\t\t<clef><sign>TAB</sign>
\t\t\t\t\t<line>5</line>
\t\t\t\t</clef>
\t\t\t\t<staff-details><staff-lines>6</staff-lines>
\t\t\t\t\t<staff-tuning line="6"><tuning-step>E</tuning-step>
\t\t\t\t\t\t<tuning-octave>5</tuning-octave>
\t\t\t\t\t</staff-tuning>
\t\t\t\t\t<staff-tuning line="5"><tuning-step>B</tuning-step>
\t\t\t\t\t\t<tuning-octave>4</tuning-octave>
\t\t\t\t\t</staff-tuning>
\t\t\t\t\t<staff-tuning line="4"><tuning-step>G</tuning-step>
\t\t\t\t\t\t<tuning-octave>4</tuning-octave>
\t\t\t\t\t</staff-tuning>
\t\t\t\t\t<staff-tuning line="3"><tuning-step>D</tuning-step>
\t\t\t\t\t\t<tuning-octave>4</tuning-octave>
\t\t\t\t\t</staff-tuning>
\t\t\t\t\t<staff-tuning line="2"><tuning-step>A</tuning-step>
\t\t\t\t\t\t<tuning-octave>3</tuning-octave>
\t\t\t\t\t</staff-tuning>
\t\t\t\t\t<staff-tuning line="1"><tuning-step>E</tuning-step>
\t\t\t\t\t\t<tuning-octave>3</tuning-octave>
\t\t\t\t\t</staff-tuning>
\t\t\t\t</staff-details>
\t\t\t</attributes><sound pan="8" tempo="120"/><barline location="left"><bar-style>heavy-light</bar-style></barline>
"""

TEMPLATE_FOOTER = """\t\t</measure>
\t\t</part>
</score-partwise>
"""


def midi_to_step_octave(midi: int):
    """Convert a MIDI note number to (step, alter, octave) for MusicXML."""
    step, alter = PITCH_CLASSES[midi % 12]
    octave = midi // 12 - 1  # MIDI 60 -> C4 → 60//12=5, 5-1=4
    return step, alter, octave


def make_note_xml(step: str, alter: int, octave: int,
                  duration: int, type_str: str,
                  string: int, fret: int) -> str:
    """Build the <note>...</note> block for one note."""
    if alter != 0:
        alter_tag = f"<alter>{alter}</alter>"
    else:
        alter_tag = ""

    note_xml = f"""\t\t\t<note><pitch><step>{step}</step>
\t\t\t\t\t{alter_tag}<octave>{octave}</octave>
\t\t\t\t</pitch>
\t\t\t\t<duration>{duration}</duration>
\t\t\t\t<voice>1</voice>
\t\t\t\t<type>{type_str}</type>
\t\t\t\t<notations><dynamics><f/>
\t\t\t\t\t</dynamics>
\t\t\t\t\t<technical><string>{string}</string>
\t\t\t\t\t\t<fret>{fret}</fret>
\t\t\t\t\t</technical>
\t\t\t\t</notations>
\t\t\t</note>
"""
    # Clean up any accidental empty lines caused by alter_tag
    note_xml = note_xml.replace("\t\t\t\t\t\n", "")
    return note_xml


def main():
    out_dir = Path("notes")
    out_dir.mkdir(exist_ok=True)

    for string in STRINGS:
        for fret in FRETS:
            midi = OPEN_MIDI[string] + fret
            step, alter, octave = midi_to_step_octave(midi)

            for dur_type, dur_value in DURATIONS.items():
                type_str = dur_type  # "16th", "eighth", "quarter"
                note_block = make_note_xml(
                    step=step,
                    alter=alter,
                    octave=octave,
                    duration=dur_value,
                    type_str=type_str,
                    string=string,
                    fret=fret,
                )

                xml_content = TEMPLATE_HEADER + note_block + TEMPLATE_FOOTER

                dur_code = DUR_CODES[dur_type]
                filename = f"note_s{string}_f{fret}_d{dur_code}.xml"
                (out_dir / filename).write_text(xml_content, encoding="utf-8")

    print("Generated 99 MusicXML files in the 'notes' folder.")


if __name__ == "__main__":
    main()
