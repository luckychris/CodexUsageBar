# CodexUsageBar: Launch-Trailer

38 Sekunden, 16:9, 1920 × 1080, 60 fps. Die Menüleiste ist das Motiv: tiefes Graphit, eine schmale Lichtkante, Grün für das erste und Orange für das zweite Limit. Die Ansichten stammen aus den App-Vorschauen mit Beispieldaten, nicht aus einer Live-Aufnahme.

| Zeit | Kamera und Bild | Text im Bild | Ton und Voiceover |
| --- | --- | --- | --- |
| 00:00–00:05 | Ein Lichtsaum fährt über die Menüleiste. Der grüne Chevron kommt aus der Unschärfe; der Dank ist ab dem ersten Bild lesbar. | Thank you, Maxime. / Artzainnn/CodexUsageBar | Leiser Klick. “Maxime, thank you for building Codex Usage Bar. You made something genuinely useful.” |
| 00:05–00:10 | Seitliche Fahrt auf die ursprüngliche Anzeige. Die Kamera landet bei `18%` und hält. | The original / One number. | “The original keeps it simple: one number, right in your menu bar.” |
| 00:10–00:16 | Die alte Anzeige öffnet sich in der Mitte. Zwei farbige Ringe übernehmen die Bildfläche; die Kamera fährt sanft näher heran. | Rings / Two limits at a glance. | Kurzer tiefer Impuls. “Rings gives each limit its own dial, so you can read both at a glance.” |
| 00:16–00:21.5 | Seitlicher Übergang in zwei getrennte Spalten. Der Fokus liegt auf Session und Weekly, mit ihren jeweiligen Reset-Zeiten. | Split / Session and week, side by side. | Trockener Klick. “Split puts the session and week side by side, with a countdown for each.” |
| 00:21.5–00:27 | Die Spalten weichen den gestapelten Segmenten. Leichte Makrofahrt nach links; Grün und Orange halten die Zuordnung. | Segments / Two meters. Less space. | Tiefer, kurzer Übergang. “Segments fits both into two compact meters. Same numbers, less room.” |
| 00:27–00:32 | Rückfahrt: Die drei neuen Ansichten landen nebeneinander, mit identischen Prozentwerten zum direkten Vergleich. | Pick your layout. / Settings › Menu bar display | Drei leise Klicks beim Einrasten. “Open Menu Bar Display in Settings. Pick whichever works for you.” |
| 00:32–00:38 | Schnitt auf die Endkarte. Eine Lichtkante klingt aus; die vollständige URL steht bis zum letzten Bild unverändert. | CodexUsageBar / Free and open source / https://github.com/luckychris/CodexUsageBar | “My fork is free and open source. Download it from GitHub.” Kurzer ruhiger Ausklang, ohne Musiktitel. |

**Voiceover:** Englisch, mit `captjt/skill-tts` und der lokalen Kokoro-Stimme `am_michael`. Dezente Klicks und kurze tieffrequente Impulse sind synthetische Geräusche; keine Musik.

**Rebuild:** `PYTHONDONTWRITEBYTECODE=1 uv run --no-project --with pillow --with opencv-python-headless python reel/render_launch.py --tts /path/to/skills/tts/scripts/tts`. Erfordert FFmpeg, die lokal installierte Cinetic-Studio-Skill und einen laufenden Kokoro-kompatiblen Dienst (`KOKORO_BASE_URL`, standardmäßig `http://127.0.0.1:8880/v1`). `CINETIC_STUDIO` überschreibt den Cinetic-Pfad; `CODEX_VOICE` wählt eine Kokoro-Stimme. Mit `--replace-voice` bleibt die vorhandene Videospur unverändert und der Export landet in `codex-usage-bar-launch-tts.mp4`.
