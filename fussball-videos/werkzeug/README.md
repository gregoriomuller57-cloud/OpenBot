# So entsteht ein Video

1. Stimme: Piper TTS (`pip install piper-tts`) mit dem Thorsten-Modell
   (`https://github.com/rhasspy/piper/releases/download/v0.0.2/voice-de-thorsten-low.tar.gz`, entpackt nach `<arbeitsordner>/voice/`).
2. `python3 tts.py <arbeitsordner> <tag>/szenen.json` – ein WAV pro Satz.
3. `python3 render.py <arbeitsordner> <tag>/video.mp4 <tag>/szenen.json` – Bild, Untertitel, Audio-Nachbearbeitung, MP4.
4. `renderlib.py` = render.py ohne Audio/Render-Teil; `python3 thumb.py <arbeitsordner> <tag>/szenen.json` baut das Titelbild.

Die Grafiken je Szene stecken in `render.py` (Funktionen `g_*`); für ein neues Thema neue `g_*`-Funktionen anlegen.
