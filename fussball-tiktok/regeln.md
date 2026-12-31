# Fußball erklärt – Themenliste für die tägliche TikTok-Serie

Jeden Tag wird ein Thema erklärt. Erledigte Themen werden durchgestrichen und nicht wiederholt.
Die nächste Folge nimmt das erste offene Thema von oben.
WICHTIG für den nächsten Lauf: Diese Liste liegt auf dem Branch der letzten Folge (zuletzt ccr-2f167aaa-d4icmb, Folge 11). Vorher `git ls-remote origin` prüfen und den neuesten Branch mit fussball-tiktok/regeln.md mergen.
Ab Folge 02: Stimme = Piper (neuronale Stimme „Thorsten“, CC0) statt espeak – siehe folge-02-handspiel/tts.py.
Ab Folge 03: Satz für Satz gesprochen, wechselndes Tempo, Atempausen und Raumklang – siehe folge-03-karten/tts.py.
Ab Folge 04: zusätzlich Sprechphrasen an Kommas mit Denkpausen, leicht wechselnde Tonhöhe je Phrase, ruhigeres Satzende – siehe folge-04-elfmeter/tts.py.
Ab Folge 05: Betonung einzelner Wörter (*Sternchen* im Skript), fallende Satzmelodie bei Aussagen, steigende bei Fragen, leise Atmer vor längeren Sätzen – siehe folge-05-vorteil/tts.py.
Ab Folge 06: „…“ im Skript erzeugt eine hörbare Denkpause; Stimmmodell de-thorsten-low von den GitHub-Releases von rhasspy/piper (v0.0.2), da huggingface.co hier gesperrt ist – siehe folge-06-var/tts.py.
Ab Folge 07: Satzende gedehnt (letztes Wort langsamer und tiefer), Stimmung je Szene (Einstieg lebhafter, Zusammenfassung ruhiger), kurze Einwürfe („Okay“, „Hä?“) locker und ohne Pause – siehe folge-07-freistoss/tts.py. Online-Stimmen (Microsoft Edge TTS, huggingface) sind aus dieser Umgebung gesperrt.
Ab Folge 08: weiche Ein-/Ausblendung jedes Sprechstücks (keine Klicks), Lautstärke-Bogen im Satz (Anfang kräftiger, Ende leiser), „Lächeln“ (mehr Höhen) in Einstieg und Abschluss, wärmerer Klang in den Erklärteilen – siehe folge-08-rueckpass/tts.py.
Ab Folge 09: De-Esser gegen scharfe S-Laute, kurze Zögerer vor betonten Wörtern, natürlichere Satzabstände, leiser Raumklang unter der Stimme – siehe folge-09-einwurf/tts.py und mix.sh.
Ab Folge 10: zügiger Satzanfang und ruhigeres Satzende, feines Schwanken der Tonhöhe gegen Monotonie, Nahbesprechung (wärmer, weniger Hall) – siehe folge-10-abstoss-ecke/tts.py. Piper per `python3.13 -m pip install piper-tts`.
Ab Folge 11: (Klammer) im Skript = Nebenbemerkung, leiser/schneller/etwas tiefer gesprochen; Phrasen im Satz überlappen weich; leicht wechselndes Grundtempo je Szene – siehe folge-11-nachspielzeit/tts.py. Edge-TTS und huggingface weiterhin gesperrt, auf GitHub gibt es nur thorsten-low.

## Erledigt
- ~~Abseits (Regel 11)~~ – Folge 01, 20.11.2026 → folge-01-abseits/
- ~~Handspiel – wann ist es strafbar? (Regel 12)~~ – Folge 02, 21.11.2026 → folge-02-handspiel/
- ~~Gelbe und Rote Karte – Verwarnung, Gelb-Rot, Platzverweis, Sperren (Regel 12)~~ – Folge 03, 26.11.2026 → folge-03-karten/
- ~~Torwart: 8-Sekunden-Regel (Regel 12)~~ – schon in einem separaten Lauf am 07.12.2026 erklärt (Branch ccr-2f167aaa-yf4niy), deshalb nicht wiederholen
- ~~Elfmeter – Ablauf, Torwart auf der Linie, Nachschuss, doppelte Berührung (Regel 14)~~ – Folge 04, 08.12.2026 → folge-04-elfmeter/
- ~~Vorteil – warum der Schiri manchmal weiterlaufen lässt (Regel 5)~~ – Folge 05, 11.12.2026 → folge-05-vorteil/
- ~~VAR – wann der Videoassistent eingreifen darf~~ – Folge 06, 14.12.2026 → folge-06-var/
- ~~Direkter vs. indirekter Freistoß (Regel 13)~~ – Folge 07, 15.12.2026 → folge-07-freistoss/ (inkl. Neben dem Platz: Freistoß-Spray)
- ~~Rückpassregel – wann der Torwart den Ball nicht aufnehmen darf (Regel 12)~~ – Folge 08, 19.12.2026 → folge-08-rueckpass/ (inkl. Neben dem Platz: warum es die Regel seit 1992 gibt, der mitspielende Torwart)
- ~~Die Vorteilsregel~~ – zusätzlich in einem separaten Lauf am 21.12.2026 (Branch ccr-2f167aaa-s608jd); Abseits auch am 03.12. und 18.12. in separaten Läufen
- ~~Einwurf – was ein falscher Einwurf ist (Regel 15)~~ – Folge 09, 22.12.2026 → folge-09-einwurf/ (inkl. Neben dem Platz: Liverpools Einwurf-Trainer Thomas Grønnemark)
- ~~Abstoß und Eckstoß (Regeln 16 und 17)~~ – Folge 10, 28.12.2026 → folge-10-abstoss-ecke/ (inkl. aktuell: Torwart > 8 Sekunden = Ecke seit 2025/26; Neben dem Platz: das „Olympische Tor“ von 1924)
- ~~Nachspielzeit – wie sie berechnet wird (Regel 7)~~ – Folge 11, 31.12.2026 → folge-11-nachspielzeit/ (inkl. aktuell: längere Nachspielzeiten seit WM 2022; Neben dem Platz: „Fergie Time“ und das CL-Finale 1999)
- Hinweis: Lauf vom 29.12.2026 (Branch anbhir) hat die Liste ebenfalls nicht gefunden und Abseits wiederholt.
- Hinweis: Läufe vom 23.–27.12.2026 (Branches upknul, rsehvv, eadx00, a9m59y) haben diese Liste nicht gefunden und Abseits/Vorteil wiederholt – die Liste hier ist maßgeblich.

## Offen (Reihenfolge = nächste Folgen)
1. Auswechslungen – fünf Wechsel, drei Gelegenheiten, Gehirnerschütterungs-Wechsel (Regel 3)
2. Torlinientechnik – wann ist der Ball wirklich drin? (Regel 10)
3. Elfmeterschießen – Ablauf und Reihenfolge (Regel 10)
4. Die Mauer – 9,15 Meter und keine Angreifer in der Mauer (Regel 13)
5. Schiedsrichtersignale – was die Gesten bedeuten (Regel 5)
6. Neben dem Platz: Die Coaching-Zone und Karten für Trainer
7. Neben dem Platz: Transferfenster und Ablösesummen
8. Neben dem Platz: Financial Fair Play
9. Neben dem Platz: Die 50+1-Regel im deutschen Fußball
10. Neben dem Platz: Wie die UEFA-Fünfjahreswertung funktioniert
11. Die Spielfeld-Maße und Markierungen (Regel 1)
12. Der Ball – Größe, Gewicht, Druck (Regel 2)
13. Ausrüstung – Schienbeinschoner, Schmuck, Trikotfarben (Regel 4)
14. Schiedsrichter-Team – Assistenten, vierter Offizieller (Regel 6)
15. Anstoß und Schiedsrichterball (Regel 8)
16. Ball im und aus dem Spiel (Regel 9)
17. Neben dem Platz: Die Taktik-Formationen (4-4-2, 4-3-3 …)
18. Neben dem Platz: Leihgeschäfte und Kaufoptionen
19. Neben dem Platz: Wie der Spielplan einer Liga entsteht
20. Notbremse – Gelb oder Rot? (DOGSO)
21. Kapitän und Kapitänsbinde – welche Rechte hat er?
22. Neben dem Platz: Was macht ein Spielerberater?
