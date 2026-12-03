"""
Handschrift -> Text  (lokal, offline)

Streamlit-App: PDF oder Foto hochladen, jede Seite wird von einem lokalen
Bildmodell (Ollama) abgeschrieben. Ergebnis als Word-Datei oder Text.
Nichts verlaesst den Rechner.

Start:  start.bat  (oder: python -m streamlit run app.py)
"""

import base64
import io
import re
import time

import pymupdf
import requests
import streamlit as st
from docx import Document
from docx.shared import Inches
from PIL import Image

# ----------------------------------------------------------------- Einstellungen
OLLAMA_URL = "http://localhost:11434"
STANDARD_MODELL = "qwen3-vl:8b"
MAX_SEITEN = 3                # mehr Seiten werden abgelehnt
MAX_MB = 10                   # muss zu .streamlit/config.toml passen
TIMEOUT_PRO_SEITE = 900       # Sekunden (15 Min.), auf langsamen Laptops noetig

OCR_ANWEISUNG = (
    "Du bist ein präzises Texterkennungssystem für handschriftliche Dokumente. "
    "Schreibe den gesamten Text auf dem Bild wörtlich ab, in der Originalsprache und in der "
    "Reihenfolge, in der man ihn liest. Korrigiere nichts, ergänze nichts, fasse nichts zusammen. "
    "Übernimm die Struktur: Überschriften als eigene Zeile mit '# ' davor, Aufzählungen mit '- ' "
    "davor, zwischen Absätzen eine Leerzeile. "
    "Wörter, die du nicht sicher lesen kannst, schreibe als [unleserlich]. "
    "Für Zeichnungen, Skizzen oder Diagramme füge an der passenden Stelle eine eigene Zeile ein: "
    "[Zeichnung: kurze Beschreibung]. "
    "Gib nur die Abschrift aus, ohne Einleitung und ohne Kommentar."
)


# ----------------------------------------------------------------- Hilfsfunktionen
def ollama_status(modell: str) -> tuple[bool, str]:
    """Prueft, ob Ollama laeuft und das Modell installiert ist."""
    try:
        r = requests.get(f"{OLLAMA_URL}/api/tags", timeout=5)
        r.raise_for_status()
    except requests.RequestException:
        return False, "Ollama läuft nicht. Bitte Ollama starten (Lama-Symbol in der Taskleiste)."
    namen = [m.get("name", "") for m in r.json().get("models", [])]
    if modell not in namen and f"{modell}:latest" not in namen:
        return False, (
            f"Das Modell **{modell}** ist nicht installiert. "
            f"In der Eingabeaufforderung einmalig ausführen: `ollama pull {modell}`"
        )
    return True, "Ollama bereit"


def seiten_als_bilder(datei_bytes: bytes, dateiname: str, max_pixel: int) -> list[Image.Image]:
    """PDF -> ein Bild pro Seite; Foto -> ein Bild. Groesse wird begrenzt."""
    bilder = []
    if dateiname.lower().endswith(".pdf"):
        doc = pymupdf.open(stream=datei_bytes, filetype="pdf")
        for seite in doc:
            laengste = max(seite.rect.width, seite.rect.height)   # in Punkt (1/72 Zoll)
            zoom = max_pixel / laengste
            pix = seite.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom))
            bilder.append(Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGB"))
        doc.close()
    else:
        bild = Image.open(io.BytesIO(datei_bytes)).convert("RGB")
        bild.thumbnail((max_pixel, max_pixel))
        bilder.append(bild)
    return bilder


def seitenzahl(datei_bytes: bytes, dateiname: str) -> int:
    if dateiname.lower().endswith(".pdf"):
        with pymupdf.open(stream=datei_bytes, filetype="pdf") as doc:
            return doc.page_count
    return 1


def bild_zu_base64(bild: Image.Image) -> str:
    puffer = io.BytesIO()
    bild.save(puffer, format="JPEG", quality=90)
    return base64.b64encode(puffer.getvalue()).decode("ascii")


def bereinigen(text: str) -> str:
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S | re.I)
    text = re.sub(r"^```[a-z]*\n?|```$", "", text.strip(), flags=re.M)
    return text.strip()


def seite_erkennen(bild: Image.Image, modell: str) -> str:
    """Schickt ein Seitenbild an das lokale Modell und gibt die Abschrift zurueck."""
    anfrage = {
        "model": modell,
        "messages": [{"role": "user", "content": OCR_ANWEISUNG, "images": [bild_zu_base64(bild)]}],
        "stream": False,
        "keep_alive": "30m",
        "options": {"temperature": 0, "num_ctx": 8192},
    }
    r = requests.post(f"{OLLAMA_URL}/api/chat", json=anfrage, timeout=TIMEOUT_PRO_SEITE)
    r.raise_for_status()
    return bereinigen(r.json().get("message", {}).get("content", ""))


def word_datei(dateiname: str, bilder: list[Image.Image], texte: list[str]) -> bytes:
    """Word: pro Seite erkannter Text, darunter das Originalbild."""
    doc = Document()
    doc.add_heading(f"Abschrift: {dateiname}", level=0)
    for nr, (bild, text) in enumerate(zip(bilder, texte), start=1):
        if nr > 1:
            doc.add_page_break()
        doc.add_heading(f"Seite {nr}", level=1)
        for zeile in text.splitlines():
            z = zeile.rstrip()
            if not z:
                continue
            if z.startswith("#"):
                doc.add_heading(z.lstrip("#").strip(), level=2)
            elif z.startswith(("- ", "* ", "• ")):
                doc.add_paragraph(z[2:].strip(), style="List Bullet")
            else:
                doc.add_paragraph(z)
        doc.add_paragraph()
        doc.add_paragraph("Original:").runs[0].italic = True
        puffer = io.BytesIO()
        bild.save(puffer, format="JPEG", quality=85)
        puffer.seek(0)
        doc.add_picture(puffer, width=Inches(6))
    ausgabe = io.BytesIO()
    doc.save(ausgabe)
    return ausgabe.getvalue()


# ----------------------------------------------------------------- Oberflaeche
st.set_page_config(page_title="Handschrift → Text", page_icon="✍️", layout="wide")
st.title("✍️ Handschrift → Text")
st.caption("Läuft vollständig auf diesem Rechner. Kein Upload ins Internet.")

with st.sidebar:
    st.header("Einstellungen")
    modell = st.text_input("Modell (Ollama)", STANDARD_MODELL)
    max_pixel = st.select_slider(
        "Bildauflösung (längste Seite in Pixel)",
        options=[1000, 1280, 1600, 2000],
        value=1600,
        help="Höher = feine Schrift besser lesbar, aber langsamer.",
    )
    st.divider()
    bereit, meldung = ollama_status(modell)
    (st.success if bereit else st.error)(meldung)
    st.caption(f"Grenzen: höchstens {MAX_SEITEN} Seiten, höchstens {MAX_MB} MB.")

datei = st.file_uploader(
    f"Laden Sie Ihr Dokument hoch (PDF oder Foto, max. {MAX_SEITEN} Seiten)",
    type=["pdf", "png", "jpg", "jpeg"],
)

if datei is None:
    st.info("Tipp: Gut ausgeleuchtete Scans oder Fotos, gerade aufgenommen, liefern die besten Ergebnisse.")
    st.stop()

daten = datei.getvalue()

if len(daten) > MAX_MB * 1024 * 1024:
    st.error(f"Die Datei ist größer als {MAX_MB} MB.")
    st.stop()

try:
    anzahl = seitenzahl(daten, datei.name)
except Exception:
    st.error("Die Datei konnte nicht gelesen werden. Ist es ein gültiges PDF oder Bild?")
    st.stop()

if anzahl > MAX_SEITEN:
    st.error(f"Das Dokument hat {anzahl} Seiten. Erlaubt sind höchstens {MAX_SEITEN}.")
    st.stop()

bilder = seiten_als_bilder(daten, datei.name, max_pixel)
schluessel = f"{datei.name}-{len(daten)}-{modell}-{max_pixel}"

st.write(f"**{datei.name}**: {anzahl} Seite(n)")

if st.session_state.get("schluessel") != schluessel:
    st.session_state["schluessel"] = schluessel
    st.session_state["texte"] = None

if st.session_state["texte"] is None:
    if st.button("Texterkennung starten", type="primary", disabled=not bereit):
        texte = []
        fortschritt = st.progress(0.0, text="Starte …")
        start = time.time()
        for nr, bild in enumerate(bilder, start=1):
            fortschritt.progress((nr - 1) / anzahl, text=f"Seite {nr} von {anzahl} wird gelesen … (kann einige Minuten dauern)")
            try:
                texte.append(seite_erkennen(bild, modell))
            except requests.Timeout:
                st.error(f"Seite {nr}: Zeitüberschreitung. Versuchen Sie eine niedrigere Bildauflösung.")
                st.stop()
            except requests.RequestException as e:
                st.error(f"Seite {nr}: Fehler bei der Anfrage an Ollama: {e}")
                st.stop()
        dauer = time.time() - start
        fortschritt.progress(1.0, text=f"Fertig in {dauer / 60:.1f} Minuten")
        st.session_state["texte"] = texte
        st.rerun()
    else:
        cols = st.columns(min(anzahl, 3))
        for nr, (spalte, bild) in enumerate(zip(cols, bilder), start=1):
            spalte.image(bild, caption=f"Seite {nr}", width="stretch")
        st.stop()

# ---- Ergebnis anzeigen und bearbeiten
texte = st.session_state["texte"]
bearbeitet = []
for nr, (bild, text) in enumerate(zip(bilder, texte), start=1):
    st.subheader(f"Seite {nr}")
    links, rechts = st.columns(2)
    links.image(bild, width="stretch")
    bearbeitet.append(
        rechts.text_area("Erkannter Text (hier korrigierbar)", text, height=600, key=f"text_{nr}")
    )

basisname = datei.name.rsplit(".", 1)[0]
c1, c2, c3 = st.columns(3)
c1.download_button(
    "📄 Als Word herunterladen",
    word_datei(datei.name, bilder, bearbeitet),
    file_name=f"{basisname}_Abschrift.docx",
    mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    type="primary",
)
c2.download_button(
    "📝 Als Text herunterladen",
    "\n\n".join(f"--- Seite {i} ---\n{t}" for i, t in enumerate(bearbeitet, start=1)),
    file_name=f"{basisname}_Abschrift.txt",
    mime="text/plain",
)
if c3.button("🔄 Neu erkennen"):
    st.session_state["texte"] = None
    st.rerun()
