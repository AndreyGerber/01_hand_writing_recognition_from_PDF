# ✍️ Handschrift → Text (lokal)

Streamlit-App, die handschriftliche Dokumente (PDF oder Foto) mit einem **lokalen Bildmodell** in normalen Text umwandelt – **vollständig offline**, ohne Cloud-Dienst. Geeignet für vertrauliche Unterlagen und den Einsatz im Unternehmen.

## Funktionen

- Upload von PDF, PNG oder JPG
- Begrenzung auf **max. 3 Seiten** und **max. 10 MB**
- Texterkennung pro Seite über [Ollama / du kannst ein anderes LLM-Modell aussuchen; sogar trainieren] (https://ollama.com) mit `qwen3-vl:8b`
- Übernahme der Struktur (Überschriften, Aufzählungen, Absätze)
- Markierung von Zeichnungen (`[Zeichnung: …]`) und unleserlichen Stellen (`[unleserlich]`)
- Originalseite und erkannter Text nebeneinander, Text direkt korrigierbar
- Export als **Word (.docx)** mit Originalbild pro Seite oder als **Text (.txt)**

## Voraussetzungen

- Windows 10/11 (macOS/Linux funktionieren ebenso). Logisch oder? Ohne einen PC wird es schwierig. 
- [Python](https://www.python.org) 3.10 oder neuer – bei der Installation „Add python.exe to PATH“ aktivieren (keine Ahnung was das ist, aber wenn Codierung, dann appropriates Tool)
- [Ollama](https://ollama.com) mit dem Bildmodell:
  ```
  ollama pull qwen3-vl:8b
  ```
- Empfohlen: 16 GB RAM. Ohne Grafikkarte dauert eine Seite mehrere Minuten. (An dieser Stelle kurzer  Hinweis: willst du es schnell haben, brauchst du einen Rennwagen / Starke Hardware, nix Geld - Rennwagen leihen / Cloudes einsetzen. Aber pass auf, die Spionage hat niemand untersagt. Aber keine Angst: so, wie ihr das falsch macht, wird es dem Feind nur noch mehr Probleme verursachen, wenn er es bei sich einsetzt.)

## Installation

```
git clone <URL dieses Repositorys>
cd handschrift-app
python -m pip install -r requirements.txt
```

Unter Windows alternativ: `installieren.bat` doppelklicken.
(das geht auch mit "KI, wie erstelle ich ein Repo in Github und lade den Code in mein Repo, damit es bei mir auf dem Rechner funktioniert")

## Start der Streamlit Präsentation

```
python -m streamlit run app.py
```

Unter Windows alternativ: `start.bat` doppelklicken. Der Browser öffnet `http://localhost:8501`.

## Konfiguration

| Einstellung | Datei | Standard |
|---|---|---|
| Max. Seiten | `app.py` → `MAX_SEITEN` | 3 |
| Max. Dateigröße (MB) | `app.py` → `MAX_MB` **und** `.streamlit/config.toml` → `maxUploadSize` | 10 |
| Modell | `app.py` → `STANDARD_MODELL` (auch in der Seitenleiste änderbar) | `qwen3-vl:8b` |
| Zeitlimit pro Seite | `app.py` → `TIMEOUT_PRO_SEITE` | 900 s |
| Anweisung an das Modell | `app.py` → `OCR_ANWEISUNG` | – |

## Datenschutz

- Die App ist nur auf dem eigenen Rechner erreichbar (`address = "localhost"`).
- Dokumente werden nur an Ollama auf `localhost:11434` geschickt und nirgends gespeichert.
- Die Nutzungsstatistik von Streamlit ist abgeschaltet (`gatherUsageStats = false`).
- Internet wird nur einmalig für die Installation von Paketen und Modell benötigt.

## Grenzen

- Die Erkennung ist gut, aber nicht fehlerfrei – Ergebnisse immer gegenlesen (geht auch gut während Kaffee-Trinken).
- Zeichnungen werden beschrieben, nicht in Text umgewandelt; das Originalbild liegt im Word-Export bei.
- Auf Rechnern ohne Grafikkarte ist die Verarbeitung langsam.

## wenn du bis hierher gescrollt hast, dann liest du auch die IKEA-Anweisung durch, bevor du schraubst. Mach's wie alle...