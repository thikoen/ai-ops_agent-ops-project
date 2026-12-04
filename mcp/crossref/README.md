# Crossref MCP: Implementierung (Option A)

Der eigene Server in `app/mcp_servers/crossref_server.py` adaptiert die öffentliche
Crossref REST API. Kein API-Key erforderlich. Wissenschaftliche Metadaten und
verfügbare Abstracts ergänzen die allgemeine Websuche des Summarizers.

## Architektur

Summarizer -> ADK McpToolset -> MCP JSON-RPC -> FastMCP-Server -> Crossref REST API.

`@mcp.tool()` macht typisierte Python-Funktionen über MCP verfügbar. FastMCP erzeugt
die Tool-Schemas aus Signaturen und Docstrings und verarbeitet `tools/list` sowie
`tools/call`. Anders als beim direkt registrierten FunctionTool läuft die Funktion
in einem separaten Serverprozess. Der Server selbst enthält kein Sprachmodell.

- `search_publications(query, limit=3)`: `GET /works?query.bibliographic=...&rows=...`
- `get_publication(doi)`: `GET /works/{doi}`

Die Antworten enthalten Titel, Autoren, Datum, DOI-Link, Publikationsort und einen
bereinigten Abstract, sofern hinterlegt. `evidence_scope` unterscheidet ausdrücklich
`metadata_only` von `metadata_and_abstract`; Volltext wird nicht abgerufen.
Maximal fünf Suchtreffer, ein 20-Sekunden-HTTP-Timeout und gekürzte Abstracts begrenzen
die Last. Fehler werden als strukturierte Ergebnisse zurückgegeben. Der feste
Crossref-Host verhindert beliebige URL-Aufrufe. Es werden keine Schreiboperationen
angeboten und keine Zugangsdaten benötigt.

## ADK-Anbindung

`app/agent_repo/summarizer_agent/mcp_tools.py` erstellt ein `McpToolset` mit einer
Allowlist der beiden Tools. Das Toolset wird in `agent.py` zur `tools`-Liste hinzugefügt.
ADK entdeckt die Schemas über MCP und stellt sie Gemini als aufrufbare Tools bereit.
Bei einem Modell-Toolaufruf leitet ADK Namen und Argumente an den MCP-Server weiter;
das Ergebnis fließt zurück in die nächste Modellantwort.

Standardmäßig startet ADK den Server automatisch mit dem Python-Interpreter der
Anwendung über `stdio`. Der absolute Skriptpfad wird relativ zu `__file__` ermittelt;
das funktioniert unter Windows und im Linux-App-Container. stdout gehört ausschließlich
dem MCP-Protokoll, SDK-Logs gehen an stderr.

Der ergänzte Agent-Prompt bevorzugt die Tools für Literatur und DOI-Abfragen,
fordert Quellenangaben und verbietet Schlussfolgerungen aus einem Titel bei fehlendem
Abstract. Private Dokumentinhalte sollen nicht als Suchanfrage weitergegeben werden.

## Docker-Alternative

Vom Repository-Root:

```powershell
docker build -f mcp/crossref/Dockerfile -t cas-crossref-mcp .
docker run -d --name cas-crossref-mcp --restart unless-stopped -p 127.0.0.1:8001:8001 cas-crossref-mcp
```

In der App-Konfiguration `.env` setzen und die Anwendung neu starten:

```dotenv
CROSSREF_MCP_URL=http://127.0.0.1:8001/mcp
```

Ohne diese Variable bleibt die automatische stdio-Anbindung aktiv. Das Dockerfile
verwendet Python 3.13, versionierte Abhängigkeiten und einen unprivilegierten Benutzer.
Es kopiert nur den Server und dessen Requirements, keine `.env` oder GCP-Credentials.
Im Container läuft Streamable HTTP auf Port 8001; der lokale Port wird ausschließlich
an Loopback gebunden. Der Server bietet keine Authentifizierung und ist für den
lokalen Kursbetrieb gedacht, nicht für eine öffentliche Freigabe. In Cloud Run kann
die App weiterhin den enthaltenen Server per stdio starten; eine separate öffentliche
Bereitstellung würde zusätzlich Authentifizierung benötigen.

## Gezielter Live-Test

```powershell
.\.venv\Scripts\python.exe -m scripts.check_crossref_mcp --agent
```

Prüft MCP-Handshake/Tool-Discovery, eine echte Literatursuche, den DOI-Abruf von
`10.1038/nature14539` (Deep learning), einen ungültigen DOI sowie ADK-Tool-Discovery.
Ein zweiter DOI (`10.70675/5843c57fz6729z4c8fzbbd4zbbb636b02630`, Improving Evaluation
Metrics for Automatic Text Summarization Methods) liefert einen hinterlegten Abstract.
Mit `--agent` wird zusätzlich der echte Summarizer aufgefordert, diesen Abstract
in drei deutschen Punkten zusammenzufassen. Der Test prüft den tatsächlichen
`get_publication`-Aufruf und eine abschließende Antwort. Ohne Flag entfallen Gemini
und dessen Kosten. Der Test verwendet eine separate In-Memory-Session.

Docker-Deployment am 04.12.2026 durchgeführt: Image `cas-crossref-mcp` gebaut,
Container `cas-crossref-mcp` gestartet und ausschließlich an `127.0.0.1:8001`
gebunden. Die lokale `.env` verbindet den Summarizer über Streamable HTTP mit
`http://127.0.0.1:8001/mcp`. Docker muss dafür laufen. `unless-stopped` startet den
Container nach einem Neustart der Docker Engine erneut, sofern er nicht bewusst
gestoppt wurde. Der Smoke-Test verwendet automatisch `CROSSREF_MCP_URL`, falls gesetzt,
sonst stdio. Discovery, Suche, DOI-Abrufe und ADK-Discovery wurden im Containerbetrieb
erfolgreich geprüft.

Verifiziert am 04.12.2026: MCP-Discovery, Suche, beide DOI-Abrufe, ungültiger DOI
und ADK-Discovery erfolgreich. Im echten Gemini-Test wurde `get_publication`
tatsächlich aufgerufen und eine deutsche Zusammenfassung des vorhandenen Abstracts
mit DOI und ausdrücklicher Abgrenzung zum Volltext zurückgegeben. Die FastAPI-
Anwendung schließt das Toolset beim Herunterfahren; der Chat-Healthcheck ist erfolgreich.

Quellen:
- https://www.crossref.org/documentation/retrieve-metadata/rest-api/
- https://github.com/modelcontextprotocol/python-sdk
- https://adk.dev/tools-custom/mcp-tools/
