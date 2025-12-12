from pathlib import Path
import xml.etree.ElementTree as ET
import csv

# ------------ CONFIG ------------

NOTES_DIR = Path("notes")   # folder with the 99 MusicXML note files
MATRIX_CSV = Path("transition_matrix.csv")
META_CSV = Path("notes_metadata.csv")

# Must match the tuning and assumptions from the generator script
OPEN_MIDI = {
    1: 52,  # E3
    2: 57,  # A3
    3: 62,  # D4
    4: 67,  # G4
    5: 71,  # B4
    6: 76   # E5
}

# Duration type codes (for labels only)
DUR_CODES = {"16th": "16", "eighth": "8", "quarter": "4"}

# Pitch classes for C major and C major chord
C_MAJOR_SCALE_PCS = {0, 2, 4, 5, 7, 9, 11}  # C, D, E, F, G, A, B
C_MAJOR_CHORD_PCS = {0, 4, 7}               # C, E, G


# ------------ SCORING FUNCTIONS ------------

def interval_score(midi_a: int, midi_b: int) -> float:
    """Score based on absolute interval size in semitones."""
    diff = abs(midi_b - midi_a)
    if diff == 0:
        return 1.0
    elif diff in (1, 2):
        return 0.9
    elif 3 <= diff <= 5:
        return 0.7
    elif diff in (6, 7):
        return 0.5
    elif 8 <= diff <= 11:
        return 0.3
    else:  # 12 or more
        return 0.2


def tonal_score(midi_b: int) -> float:
    """
    Score based on how well the note B fits C major and the C major chord.
    Only depends on B (destination note) for now.
    """
    pc = midi_b % 12
    in_scale = pc in C_MAJOR_SCALE_PCS
    in_chord = pc in C_MAJOR_CHORD_PCS

    if in_scale and in_chord:
        return 1.0
    elif in_scale:
        return 0.8
    else:
        return 0.2


def guitar_score(string_a: int, fret_a: int, string_b: int, fret_b: int) -> float:
    """
    Simple playability score based on fret distance (same as we discussed),
    ignoring string change for now. You can extend this easily later.
    """
    df = abs(fret_b - fret_a)

    if df <= 2:
        base = 1.0
    elif df <= 5:
        base = 0.8
    elif df <= 9:
        base = 0.6
    else:
        base = 0.4

    # Optional: small penalty for changing strings
    ds = abs(string_b - string_a)
    if ds == 0:
        penalty = 1.0
    elif ds == 1:
        penalty = 0.9
    else:
        penalty = 0.8

    return base * penalty


def transition_quality(note_a: dict, note_b: dict) -> float:
    """
    Q(A→B) = 0.4 * interval_score + 0.4 * tonal_score + 0.2 * guitar_score
    """
    i_score = interval_score(note_a["midi"], note_b["midi"])
    t_score = tonal_score(note_b["midi"])
    g_score = guitar_score(
        note_a["string"], note_a["fret"],
        note_b["string"], note_b["fret"]
    )

    return 0.4 * i_score + 0.4 * t_score + 0.2 * g_score


# ------------ LOADING NOTES FROM XML ------------

def parse_note_xml(path: Path) -> dict:
    """
    Parse a single-note MusicXML file and return a dict with:
    - string, fret, duration_type, midi, label
    """
    tree = ET.parse(path)
    root = tree.getroot()

    # Get the <note> element
    note_el = root.find(".//note")
    if note_el is None:
        raise ValueError(f"No <note> found in {path}")

    # Get duration type from <type>
    type_el = note_el.find("type")
    if type_el is None or type_el.text is None:
        raise ValueError(f"No <type> in note for {path}")
    duration_type = type_el.text.strip()  # "16th", "eighth", "quarter"

    # Get string and fret from <technical>
    tech_el = note_el.find(".//technical")
    if tech_el is None:
        raise ValueError(f"No <technical> (string/fret) in note for {path}")

    string_el = tech_el.find("string")
    fret_el = tech_el.find("fret")
    if string_el is None or fret_el is None:
        raise ValueError(f"No <string> or <fret> in {path}")

    string = int(string_el.text.strip())
    fret = int(fret_el.text.strip())

    # Compute MIDI pitch from string + fret
    if string not in OPEN_MIDI:
        raise ValueError(f"Unexpected string {string} in {path}")
    midi = OPEN_MIDI[string] + fret

    # Build a label for rows/columns
    dur_code = DUR_CODES.get(duration_type, duration_type)
    label = f"s{string}_f{fret}_d{dur_code}"

    return {
        "file": path.name,
        "string": string,
        "fret": fret,
        "duration_type": duration_type,
        "midi": midi,
        "label": label,
    }


def load_all_notes(notes_dir: Path):
    """
    Load and parse all XML files in notes_dir.
    Returns a list of note dicts, sorted for consistency.
    """
    notes = []
    for xml_path in sorted(notes_dir.glob("*.xml")):
        note = parse_note_xml(xml_path)
        notes.append(note)

    # Sort by (string, fret, duration_type) for a consistent order
    dur_order = {"16th": 0, "eighth": 1, "quarter": 2}

    notes.sort(key=lambda n: (
        n["string"],
        n["fret"],
        dur_order.get(n["duration_type"], 99)
    ))

    return notes


# ------------ MAIN: BUILD MATRIX & EXPORT ------------

def main():
    if not NOTES_DIR.exists():
        raise SystemExit(f"Notes directory '{NOTES_DIR}' does not exist.")

    notes = load_all_notes(NOTES_DIR)
    n = len(notes)
    print(f"Loaded {n} notes.")

    # Compute Q matrix
    matrix = [[0.0 for _ in range(n)] for _ in range(n)]

    for i in range(n):
        for j in range(n):
            matrix[i][j] = transition_quality(notes[i], notes[j])

    # Export metadata (index → note info)
    with META_CSV.open("w", newline="", encoding="utf-8") as f_meta:
        writer = csv.writer(f_meta)
        writer.writerow(["index", "label", "file", "string", "fret", "duration_type", "midi"])
        for idx, note in enumerate(notes):
            writer.writerow([
                idx,
                note["label"],
                note["file"],
                note["string"],
                note["fret"],
                note["duration_type"],
                note["midi"],
            ])

    # Export matrix as CSV
    with MATRIX_CSV.open("w", newline="", encoding="utf-8") as f_mat:
        writer = csv.writer(f_mat)

        # Header row: empty cell + labels
        header = [""] + [note["label"] for note in notes]
        writer.writerow(header)

        # Each row: label + Q(A→B) for all B
        for i, note in enumerate(notes):
            row = [note["label"]] + matrix[i]
            writer.writerow(row)

    print(f"Saved transition matrix to '{MATRIX_CSV}'")
    print(f"Saved notes metadata to '{META_CSV}'")


if __name__ == "__main__":
    main()
