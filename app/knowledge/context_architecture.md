# Kontext und Speicher im Agententeam

Quelle: selbst erstellte technische Lernnotiz, Version 1, 04.12.2026.

Sessions enthalten den Gesprächsverlauf. Lokale In-Memory-Sessions gehen bei einem
Neustart verloren. Memory Bank extrahiert wiederverwendbare Erinnerungen aus
Gesprächsereignissen. Diese Erinnerungen sind nutzer- und anwendungsbezogen und
müssen mit einer Suchanfrage wieder in den Modellkontext geladen werden.

Der Artifact Service verwaltet Dateien und Versionen. Im Kursprojekt speichert er
Markdown und PDFs in Google Cloud Storage. Persistente Speicherung allein bedeutet
nicht, dass jede neue Session automatisch Zugriff auf alte Dateien erhält.

RAG zerlegt einen Wissenskorpus in Chunks, erzeugt Embeddings und sucht zur Frage
passende Ausschnitte. Das Modell formuliert seine Antwort mit diesen Ausschnitten.
RAG trainiert keine Modellgewichte. Ein Retrieval-Score ist keine Wahrscheinlichkeit,
dass eine Aussage wahr ist. Quellen können unvollständig oder veraltet sein.

MCP bietet standardisierte Tool-Aufrufe. A2A delegiert eine Aufgabe an einen externen
Agenten. Das Team erstellt erst eine Zusammenfassung und lässt sie anschließend
über A2A kritisieren. Beide Agenten können Fehler machen; Quellenbezug bleibt nötig.
