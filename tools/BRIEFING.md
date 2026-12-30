# Anleitung für den täglichen Lauf (Podcast „Mittelstand am Morgen“)

Der Podcast heißt seit 20.12.2026 „Mittelstand am Morgen“ (früher „Morgenlage“; Repo und Feed-URL bleiben gleich).
Die Sprecherin heißt Milena, ohne Nachnamen. Nichts hinzuerfinden: keine Namen, Zahlen, Zitate oder Fakten, die nicht aus einer abgerufenen Quelle stammen.


Ziel: Bis spätestens 05:00 Uhr Europe/Berlin liegt die neue Folge im Feed, damit sie um 05:34 auf Spotify ist.

## 1. Recherche (Nachrichten der letzten ~24 Stunden, Stand: jetzt)
Nutze WebSearch (mode "extended" für den Tagesüberblick) und WebFetch. Bevorzuge seriöse Quellen:
tagesschau.de, dpa/dpa-AFX, Handelsblatt, FAZ, Börsen-Zeitung, Reuters, Bundesbank, EZB, Destatis,
ifo, bundesregierung.de, bundestag.de, Europäische Kommission, Euronews; für KI auch Herstellerblogs,
The Verge, heise.de. Jede Zahl muss aus einer abgerufenen Quelle mit passendem Datum stammen.
Keine erfundenen Werte. Wenn ein Datum unklar ist, Meldung weglassen. Nichts wiederholen, was in den
letzten zwei Folgen (scripts/) schon ausführlich vorkam, außer es gibt Neues dazu.

Am Montag auch das Wochenende abdecken. Kalender beachten (Feiertage, anstehende Termine des Tages,
z. B. Zinsentscheide, Konjunkturdaten, Gipfel, Wahlen).

## 2. Skript (scripts/JJJJ-MM-TT.md)
- Deutsch, Hörer wird gesiezt, freundlich-sachlicher Moderationston, kurze Sätze, fürs Hören geschrieben.
- Länge: 1.300 bis 1.400 Wörter (ergibt ca. 10 Minuten; mit dem langsameren Tempo ca. 135 Wörter pro Minute). Diese Länge gilt, auch wenn der Auftrag des Laufs eine ältere Zahl nennt.
- Keine Regieanweisungen oder Sprechhinweise im Text: alles außer `##`-Überschriften und dem Quellenblock wird vorgelesen.
- Zahlen: Dezimalzahlen immer in Ziffern mit Komma schreiben („2,75 Prozent“, „1,78 Billionen Euro“,
  „1,91 Milliarden Euro“). Niemals „einer Komma …“ oder „eine Komma …“ ausschreiben, das wird falsch
  vorgelesen; wenn ausgeschrieben, dann „eins Komma sieben acht“. Ganze Zahlen und Jahreszahlen in Ziffern.
  Abkürzungen beim ersten Mal auflösen.
- Aufbau:
  1. Begrüßung: Milena stellt sich vor, z. B. „Guten Morgen, ich bin Milena, und das ist Mittelstand am Morgen,
     heute am Montag, dem 21. Dezember.“ Direkt danach immer wörtlich der KI-Hinweis (rechtlich nötig,
     KI-Verordnung Art. 50): „Diese Folge wurde automatisch mit künstlicher Intelligenz recherchiert und gesprochen.“
     Dann Themenvorschau in einem Satz (~60 Wörter)
  2. Wirtschaft: Deutschland und weltweite Einflüsse auf Deutschland, Märkte, Energie (~550 Wörter)
  3. Politik: Deutschland und EU (~450 Wörter)
  4. KI-Neuheiten mit Einordnung, was es für Deutschland/Unternehmen bedeutet (~350 Wörter)
  5. Abschluss (~80 Wörter): die drei wichtigsten Punkte in einem Satz, Termine des Tages, dann eine kreative,
     augenzwinkernde Schlusspointe mit Bezug auf Themen dieser Folge (charmant, nie albern oder abwertend,
     keine Witze über Opfer, Unglücke oder Personen), dann „Kommen Sie gut in den Tag, ich bin morgen früh
     wieder für Sie da.“ (genau so, ohne Namen am Ende: nach „Ihre Milena …“ erfindet die Stimme sonst einen Nachnamen) Beispiel (Folge mit EZB-Zinserhöhung, vertagtem EU-Haushalt, KI-Krediten):
     „Die EZB hebt die Zinsen, Brüssel vertagt seinen Haushalt, und die KI-Branche leiht sich
     siebzehn Milliarden Dollar. Falls bei Ihnen heute also etwas liegen bleibt: Sie befinden sich in bester
     Gesellschaft. Nur bitte nicht gleich bis zum einundzwanzigsten Januar vertagen.“ Jeden Tag eine neue Pointe.
     Humor trocken und dezent formulieren: keine Ausrufezeichen, keine Umgangssprache wie „mal eben“,
     „haha“ oder Emojis, denn die Stimme reagiert darauf sonst mit Lachen (Philipp möchte kein Lachen).
- Überschriften mit `##` (werden nicht vorgelesen). Ganz unten nach einer Zeile `---` die Quellenliste
  (wird nicht vorgelesen).
- Themenauswahl wie bisher beibehalten (Philipp findet sie genau richtig).
- Mittelstandsbezug: Pro Folge bei EINEM passenden Thema kurz einordnen, was es für mittelständische
  Unternehmen bedeutet (ein bis zwei Sätze, natürlich eingebettet). Nicht erzwingen: wenn kein Thema
  passt, weglassen.
- Neutral und umfassend berichten (Philipps Vorgabe, gilt für alle Themen): Bei Konflikten, Kriegen und Streitfragen
  die relevanten Handlungen und Positionen aller Seiten nennen, nicht nur einer. Beispiel Russland-Ukraine: neben
  russischen Angriffen auf die Ukraine auch ukrainische Angriffe auf Russland bzw. besetzte Gebiete melden, wenn es
  sie im Berichtszeitraum gab, jeweils mit Ort und Folgen. Dafür gezielt auch danach suchen (z. B. „Ukraine Angriff
  Russland Drohnen“ mit Datum). Angaben von Konfliktparteien zuschreiben („nach russischen Angaben“, „laut Kiew“),
  belegte Tatsachen klar als solche benennen. In der Politik Regierung und Opposition, bei Gesetzen Befürworter und
  Kritiker kurz zu Wort kommen lassen. Keine wertenden Adjektive, keine eigene Meinung.
- Keine wörtlichen Zitate über 15 Wörter, alles in eigenen Worten.

## 3. Vertonen und veröffentlichen
```
python3 tools/tts.py scripts/DATUM.md /tmp/folge.mp3 --voice Aoede
python3 tools/publish.py /tmp/folge.mp3 --date DATUM --title "Mittelstand am Morgen vom TAG. MONAT: Thema 1, Thema 2, Thema 3" --summary "2 Sätze" --push
```
Vorher `git add scripts/DATUM.md` (publish.py --push nimmt alles mit).
Bei HTTP 429 von Gemini: tts.py wiederholt selbst und weicht bei erschöpftem Tageskontingent (10 Aufrufe pro
Modell und Tag im Gratiskontingent) automatisch auf andere TTS-Modelle aus. Keine Testaufrufe machen.

## 4. Prüfen
`gh api repos/phher/morgenlage/commits --jq '.[0].commit.message'` muss die neue Folge zeigen.
(phher.github.io ist aus der Cloud-Umgebung nicht erreichbar; GitHub Pages baut nach dem Push
in ein bis zwei Minuten neu.)
