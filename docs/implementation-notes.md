# Agentic AI Engineering

This guide walks you through setting up a GCP account, the Google Cloud CLI, and the agentic AI application that we will extend throughout the lecture. Follow all steps in order. By the end you will have the application running locally — a greeting agent will be ready to answer your questions and help you prepare for the upcoming sessions.

## 1. Prerequisites

Install
- [Python 3.15.2](https://www.python.org/downloads/release/python-3152/)
  - **Windows:** check "Add Python to PATH" during installation, or set manually:
    - `PATH` — add `C:\Users\<YOU>\AppData\Local\Programs\Python\Python315\` and `...\Scripts\`
    - `PYTHONPATH` — (optional) path to your project root so imports resolve correctly
  - **macOS / Linux:** Python is typically available on `PATH` automatically after install
- Create a [Google Cloud Platform](https://console.cloud.google.com) account if you don't already have one
- Install [Google Cloud CLI](https://docs.cloud.google.com/sdk/docs/install-sdk) following the instructions in the link.

## 2. Google Cloud Setup

### 2.1 Create a GCP project

1. Go to [Google Cloud Console — New Project](https://console.cloud.google.com/projectcreate)
2. Enter a **Project name** (e.g. `agentic-ai-engineering`)
3. Select a **Billing account** (required for Gemini Enterprise Agent Platform and Cloud Run)
4. Click **Create** and wait for the project to be provisioned
5. Note your **Project ID** (shown below the project name) — you will need it in later steps

> **Tip:** The project ID is immutable and globally unique. It may differ from the project name.

### 2.2 Set a GCP billing limit

1. Open the [Google Cloud Console - Billing](https://console.cloud.google.com/billing)
2. Select the **billing account** linked to your project
3. In the left menu, click **Budgets & Alerts**
4. Click **Create Budget**
5. Choose:
   - **Scope:** Billing account or project
   - **Budget amount:** e.g. $50/month
6. Set **alert thresholds:** 50%, 90%, 100%

This will notify you by email when spending reaches each threshold.


### 2.3 Google Login & Authentication

Initialize gcloud and log in:

```bash
gcloud init
```

List authenticated accounts:

```bash
gcloud auth list
```

If necessary, switch to the correct account:

```bash
gcloud config set account <YOUR_ACCOUNT_EMAIL>
```

Verify the active project:

```bash
gcloud config get-value project
```

Set the active project, if necessary:

```bash
gcloud config set project <PROJECT_ID>
```

Log in and create Application Default Credentials (ADC):

```bash
gcloud auth application-default login
```

Set the ADC quota project, if a corresponding error message appears:

```bash
gcloud auth application-default set-quota-project <PROJECT_ID>
```

> **Note:** The ADC credentials file is saved at:
> - **Windows:** `%APPDATA%\gcloud\application_default_credentials.json`
> - **macOS / Linux:** `~/.config/gcloud/application_default_credentials.json`
>
> Add this path to your `.env` as `GOOGLE_APPLICATION_CREDENTIALS`.

More help: [gcloud CLI cheat sheet](https://docs.cloud.google.com/sdk/docs/cheatsheet)

### 2.4 Create a Cloud Storage bucket

Create a bucket to store agent artifacts:

```bash
gcloud storage buckets create gs://<BUCKET_NAME> \
  --project=<PROJECT_ID> \
  --location=europe-west3 \
  --uniform-bucket-level-access
```

Replace `<BUCKET_NAME>` with a globally unique name (e.g. `agentic-ai-eng-<PROJECT_ID>`), then set it in `.env`:

```env
GOOGLE_CLOUD_STORAGE_BUCKET=<BUCKET_NAME>
```

> **Note:** Bucket names are globally unique across all GCP projects. A common convention is to include your project ID in the name to avoid conflicts.

### 2.5 Enable the Gemini Enterprise Agent Platform API

Enable the [Gemini Enterprise Agent Platform API](https://console.cloud.google.com/apis/enableflow?apiid=aiplatform.googleapis.com) (formerly Vertex AI, service ID `aiplatform.googleapis.com`), or run:

```bash
gcloud services enable aiplatform.googleapis.com --project=<PROJECT_ID>
```


## 3. IDE Setup — VS Code (Recommended)

Install [Visual Studio Code](https://code.visualstudio.com/) and open the project folder.

### 3.1 Create the virtual environment and select the interpreter

VS Code can create the `.venv` and register the Python interpreter in one step — no terminal required:

1. Open the Command Palette: `Ctrl+Shift+P`
2. Type **Python: Create Environment** and press Enter
3. Select **Venv**
4. Select **Python 3.15.2** as the base interpreter
5. When asked which dependencies to install, tick **`pyproject.toml`** — VS Code will install all packages automatically

VS Code sets the new environment as the active interpreter immediately. You will see **('.venv': venv)** in the status bar at the bottom-left. New terminals opened inside VS Code will have the environment activated automatically.

> **Tip:** If the `.venv` already exists (e.g. created with `python -m venv .venv` in the terminal), skip the steps above. Use **Python: Select Interpreter** instead and choose the **('.venv': venv)** entry.

Activate the virtual environment:

**Windows (PowerShell):**
```powershell
& .\.venv\Scripts\Activate.ps1
```

**macOS / Linux (bash / zsh):**
```bash
source .venv/bin/activate
```

### 3.2 AI Coding Assistant — Claude Code in VS Code

[Claude Code](https://code.claude.com/docs/en/vs-code) is the agentic coding assistant we use throughout the lecture. It runs inside VS Code, reads the project, explains code, proposes changes as diffs, and runs commands. It is included with a Claude Pro subscription. You don't need an API key.

> **Note:** This guide covers VS Code only. If you use a different IDE, you are responsible for setting up Claude Code there yourself. The [Claude Code documentation](https://code.claude.com/docs) is a good starting point.

#### Subscribe to Claude Pro with monthly billing

1. Go to [claude.ai](https://claude.ai) and sign up or log in
2. Click your initials or name in the lower-left corner, then **Settings → Billing**
3. Click **Upgrade plan**, then **Get Pro plan**
4. Select the **monthly** billing period
5. Enter your payment details and click **Subscribe**

#### Install the VS Code extension

Requires **VS Code 1.94.0 or later** (check under **Help → About**).

1. Open the Extensions view: `Ctrl+Shift+X` (macOS: `Cmd+Shift+X`)
2. Search for **Claude Code** (publisher: Anthropic, ID `anthropic.claude-code`) and click **Install**
3. If the extension doesn't appear afterwards, run **Developer: Reload Window** from the Command Palette

#### Sign in with your Pro account

1. Open Claude Code: click the **Spark icon** in the editor toolbar (top-right, visible when a file is open) or in the Activity Bar (left). You can also click **✻ Claude Code** in the status bar (bottom-right).
2. Click **Sign in** and complete authorization in the browser using your Claude Pro account
3. Return to VS Code. The **Learn Claude Code** walkthrough appears, and you can reopen it later via **Claude Code: Open Walkthrough**.

See [section 7](#7-working-with-claude-code) for how to use Claude Code.

## 4. Project Setup

With the `.venv` activated (section 3.1), install [uv](https://docs.astral.sh/uv/) into it. You don't need a global uv installation:

```bash
pip install uv
```

Install dependencies and set up the project:

```bash
uv lock
uv sync
uv pip install -e .
```

`uv sync` also installs the `dev` dependency group: pytest and the ADK evaluation tools. The Cloud Run image doesn't include them.

## 5. Configure `.env`

Copy the example and fill in your values:

```bash
cp .env.example .env
```

Required variables:

- `GOOGLE_APPLICATION_CREDENTIALS` — path to your ADC credentials file
- `GOOGLE_CLOUD_PROJECT` — your GCP project ID
- `GOOGLE_CLOUD_STORAGE_BUCKET` — your Cloud Storage bucket name

## 6. Run the Application locally

```bash
uvicorn agentic_ai_main:app --reload --port 8000
```

The application will be available at **http://localhost:8000**. The chat interface is served at the root path `/`.

When you open the chat, the **greeting agent** welcomes you. It is the default agent: a teaching assistant for this lecture. Ask it for help with setting up and running the project, or for resources to prepare for the upcoming sessions.

## 7. Working with Claude Code

### 7.1 Chat with Claude Code

You work with Claude Code through its chat panel:

1. Open the panel (Spark icon or **✻ Claude Code** in the status bar) and type your request in the prompt box at the bottom, e.g. *"Explain how the greeting agent is wired into the FastAPI app"*
2. Press `Enter` to send and `Shift+Enter` for a new line
3. Claude answers in the chat. When it wants to edit a file or run a command, it shows the change in the chat and asks for your approval, depending on the permission mode.

Useful chat features:

- **Context:** Claude automatically sees the open file and any code you have selected in the editor. You can paste images from the clipboard into the prompt box and drag in files while holding `Shift`.
- **Several chats:** each conversation keeps its own history. Use **Open in New Tab** from the Command Palette to work on several tasks in parallel.
- **Session history:** click the **Session history** button at the top of the panel to search, resume, rename or archive earlier chats
- **Slash commands:** type `/` in the prompt box for the command menu, e.g. `/model` to switch the model, `/plan` to plan before editing, `/compact` to free up context in long chats, and `/usage` to check how much of your Pro limit you have used

### 7.2 Using Claude Code in this project

- **Reference files** with `@`, e.g. `@app/agent_repo/greeting_agent/agent.py` or `@app/` for a folder. Press `Alt+K` (macOS: `Option+K`) to insert the current selection with line numbers.
- **Permission modes** (bottom of the prompt box): **Manual** asks before every edit and command. This is a good starting point because you review each change as a side-by-side diff. **Plan** proposes a plan first and waits for your approval.
- **Shortcuts:** `Ctrl+Esc` (macOS: `Cmd+Esc`) toggles focus between the editor and Claude. `Ctrl+Shift+Esc` (macOS: `Cmd+Shift+Esc`) opens Claude in a new tab.
- **Troubleshooting:** run **Claude Code: Show Logs** from the Command Palette.

> **Note:** The extension doesn't add the `claude` command to your terminal. To use Claude Code in the integrated terminal as well, install the [standalone CLI](https://code.claude.com/docs/en/setup).

## 8. Hands-on: Summarizer-Agent

Im Chat http://localhost:8000 den **Summarizer** auswählen. Text einfügen oder über
Büroklammer TXT, Markdown (.md) oder PDF anhängen, dann **Send**. Bei einem Upload
ohne Nachricht wird automatisch eine Zusammenfassung angefordert. Unterstützt:
maximal 3 Dateien mit zusammen 5 MiB; Textdateien müssen UTF-8-kodiert sein.
**Enter** sendet, **Shift+Enter** fügt eine neue Zeile ein. Für unabhängige Dokumente
kann über **New Session** eine frische Unterhaltung begonnen werden.

### Was ist neu, und warum?

- `app/agent_repo/summarizer_agent/agent.py`: ein ADK `LlmAgent` mit eigenem Namen,
  Beschreibung, Prompt und dem vorhandenen `DEFAULT_LLM_MODEL`. Die Temperatur 0.2
  reduziert kreative Variation, garantiert aber keine faktische Korrektheit.
- `app/agent_repo/summarizer_agent/prompt.py`: Verhalten separat von der technischen
  Konfiguration. Kurze Quellen ergeben kurze Stichpunkte, lange Dokumente eine
  Übersicht mit Kernaussagen und vorhandenen Maßnahmen. Zahlen, Negationen und
  Unsicherheiten sollen erhalten bleiben. Dokumentinhalte gelten als Daten,
  nicht als neue Systemanweisungen. Das ist eine Verhaltensregel, keine Garantie.
- `app/agent_repo/agent_registry.py`: Registrierung und UI-Metadaten inklusive
  `supports_uploads` und `has_artifacts`. Die bestehende Engine kann den Agenten
  dadurch auflisten und auswählen; ein zweiter Webserver ist nicht erforderlich.
- `app/handlers/document_uploads.py`: gemeinsame Dateiprüfung und Umwandlung in
  Google-GenAI-`Content`/`Part`. TXT/Markdown wird als Text übergeben, PDF als
  `inline_data` mit MIME-Typ und Originaldateiname. Ungültige Anhänge werden nicht
  stillschweigend weggelassen, sondern als Fehler angezeigt.
- `app/handlers/ws_connection_handler.py`: prüft Uploads vor dem Agent-Aufruf.
  `agent_team_handler.py` verwendet die gemeinsame Content-Konvertierung.
- `app/ui/chat.html`, `app/ui/js/chat.js`, `app/ui/css/chat.css`: Büroklammer anhand
  der Agent-Fähigkeit, Dateiauswahl/Vorschau/Entfernen, Größenprüfung und ein
  mehrzeiliges Textfeld. Senden wartet auf das Einlesen der Dateien.

### Die ADK-Zutaten

1. `LlmAgent`: definiert Identität, Modell, Anweisungen und optionale Tools.
2. `instruction`: bestimmt das gewünschte Verhalten; hier die Zusammenfassungsregeln.
3. `Content` mit `Part`: transportiert Benutzertext und Dokumentinhalt zum Modell.
4. `App` und `Runner`: die vorhandene Engine verpackt und führt den Agenten aus.
   `Runner.run_async(...)` liefert ADK-Events, aus denen Chatantworten entstehen.
5. `SessionService`: verwaltet Gesprächsverlauf und Zustand. Lokal verwendet dieses
   Projekt InMemorySessionService; nach einem Serverneustart ist der Verlauf weg.
6. `ArtifactService` und Plugin: das vorhandene `SaveFilesAsArtifactsPlugin` speichert
   binäre PDF-Anhänge in GCS und hängt eine Dateireferenz an die Modellnachricht.
   Das ADK-Tool `load_artifacts` kann gespeicherte Dokumente bei Bedarf erneut laden.
   TXT/Markdown bleiben Text im Gespräch; die Zusammenfassung selbst steht im Chat.

Ablauf: Browser -> WebSocket -> Upload-Prüfung -> Content/Parts -> ADK Runner ->
Gemini -> ADK-Events -> WebSocket -> Zusammenfassung im Browser.

Das Zusammenfassen selbst braucht kein eigenes Python-Tool: Es ist eine Fähigkeit
von Gemini. `load_artifacts` ergänzt nur den Zugriff auf gespeicherte Dateien.
Eine Vektordatenbank, RAG-Pipeline oder ein Multi-Agent-System ist für diese kleine
Aufgabe nicht nötig. Dateien werden zur Verarbeitung an Google übermittelt; PDFs
werden durch das bestehende Plugin im konfigurierten Cloud-Storage-Bucket gespeichert.
Ein Session-Neustart löscht diese Cloud-Dateien nicht automatisch.

### Selbst ausprobieren und erklären

- Text einfügen: „Fasse diesen Text in drei Stichpunkten zusammen: ...“
- Datei hochladen: „Fasse das PDF für eine Projektleitung zusammen. Nenne Risiken
  und offene Entscheidungen, aber nur, wenn sie im Dokument stehen.“
- Folgefrage: „Kürze die Zusammenfassung auf zwei Sätze.“
- Zwei Dateien: „Vergleiche die Kernaussagen und kennzeichne Widersprüche.“

Bewerte am Original: Stimmen Zahlen und Namen? Bleiben Verneinungen erhalten?
Werden Vorschläge als Vorschläge dargestellt? Ist die Zusammenfassung kürzer?
Werden fehlende Informationen benannt statt ergänzt? Eine erfolgreiche HTTP-Antwort
allein sagt nichts über die Qualität der Zusammenfassung aus.

### Tests und Grenzen

Mit aktivierter virtueller Umgebung:

```bash
python -m pytest tests/test_document_uploads.py -o addopts='' -q
```

Die Tests prüfen Content-Konvertierung, Dateinamen, UTF-8, kaputte Uploads,
Dateityp-/Anzahl-/Größenlimits und die Agent-Metadaten ohne GCP-Aufruf.
Zusätzlich wurden Text, TXT-Upload ohne Nachricht und ein PDF über den echten
WebSocket-Chat getestet; das PDF wurde unter seinem Originalnamen als Artefakt gespeichert.

Diese Version unterstützt keine DOCX-Dateien und teilt große Dokumente nicht in
Chunks auf. Bei sehr großen PDFs oder Scans bleiben Modellkontext, Lesbarkeit und
Laufzeit Grenzen; der PDF-Dateikopf-Test ist keine vollständige PDF-Validierung.
Die bestehende 90-Sekunden-Grenze sowie Verbindungsfehlermeldungen bleiben aktiv.
Lokale Sitzungen sind im Kursprojekt pro Agent geteilt, nicht pro Browser-Nutzer
isoliert. Das ist ein lokales Lernprojekt, noch kein produktiver Mehrbenutzer-Dienst.

ADK-Dokumentation: https://adk.dev/agents/llm-agents/
Agent Runtime: https://adk.dev/runtime/
Artefakte: https://adk.dev/artifacts/

## 9. Web-Tools: Implementierung

`app/agent_repo/summarizer_agent/web_tools.py` definiert zwei kleine spezialisierte
`LlmAgent`-Instanzen: `search_web` mit `tools=[google_search]` und
`read_url_context` mit `tools=[url_context]`. Beide werden als `AgentTool` dem
Summarizer bereitgestellt. Dadurch enthält jede Gemini-Anfrage entweder das native
Tool oder die normalen Function Declarations; modellabhängige Einschränkungen beim
Mischen dieser Tool-Typen werden vermieden. Es ist kein Gesprächstransfer:
Der Spezialist liefert sein Ergebnis an den Summarizer zurück.

Die Registrierung in `agent.py` lautet:

```python
tools=[load_artifacts, search_web, read_url_context, load_web_page]
```

`load_web_page` wird direkt aus `google.adk.tools.load_web_page` importiert.
ADK wandelt die Python-Funktion automatisch in ein `FunctionTool` um. Funktionsname,
Docstring und typisierte Parameter ergeben das Schema für das Modell. Das Modell
erzeugt einen Function Call mit Argumenten; der Runner führt die Funktion aus und
gibt das Ergebnis als Function Response zurück. Anschließend formuliert das Modell
die Antwort. Bei `AgentTool` führt dieser Schritt stattdessen den spezialisierten
Agenten aus. Google Search und URL Context selbst laufen innerhalb von Gemini,
nicht als lokaler Python-HTTP-Aufruf.

| Tool | Eingabe / Zweck | Ausführung und Grenzen |
|---|---|---|
| `google_search` | Recherchefrage, aktuelle Informationen, Quellen finden | Google/Gemini sucht; Suchtreffer sind keine vollständige Seitenextraktion |
| `url_context` | Konkrete öffentliche URLs lesen und auswerten | Gemini ruft URL-Inhalte ab; Verfügbarkeit und unterstützte Inhalte sind modellabhängig |
| `load_web_page` | Konkrete URL als HTML-Text laden | Python auf dem App-Server: HTTP-Abruf, BeautifulSoup/lxml, Text zurück an das Modell; kein JavaScript, kein Login, keine Suche |

Die installierte ADK-Implementierung von `load_web_page` filtert Textzeilen mit
höchstens drei Wörtern heraus: kurze Überschriften/Tabellenwerte können fehlen.
Sie blockiert private Zieladressen und folgt keinen Redirects. Diese Grenzen sind
beim Vergleich mit URL Context relevant. `beautifulsoup4` und `lxml` wurden deshalb
als direkte Laufzeitabhängigkeiten in `pyproject.toml` und `uv.lock` ergänzt.

Der Prompt wählt nach Aufgabe: Recherche -> Search, vorgegebene URL -> URL Context,
explizite HTML-Extraktion -> load_web_page. Ein gewünschter Tool-Vergleich ruft alle
angeforderten Methoden auf und kennzeichnet die Ergebnisse. Upload-Zusammenfassungen
lösen weiterhin keine zusätzliche Web-Recherche aus. Quellenlinks, ehrliche
Abruffehler und die Trennung von Web-Inhalten und Steueranweisungen sind vorgegeben.
`propagate_grounding_metadata=True` erhält Grounding-Metadaten der AgentTools;
die vorhandene Chat-UI zeigt weiterhin die Textantwort, keine neue Grounding-Karte.

Tradeoff: Die AgentTool-Kapselung benötigt zusätzliche Modellaufrufe und damit Zeit
und Tokens. Die bestehende 90-Sekunden-Grenze gilt weiterhin für die gesamte Antwort.
Kurzprüfung: Imports/Tool-Registrierung und HTML-Abruf; keine vollständige Live-
Evaluation aller Gemini-Tools. Die Backend-Unterstützung bleibt im konkreten
GCP-Projekt zur Laufzeit relevant.

Referenzen: https://adk.dev/tools/limitations/ und https://adk.dev/tools-custom/function-tools/

## 10. Eigener MCP-Server für wissenschaftliche Literatur (Option A)

Der Summarizer verfügt über `search_publications` und `get_publication` aus einem
eigenen Crossref-MCP-Server. ADK startet ihn lokal automatisch über stdio. Alternativ
kann dasselbe Serverskript über Streamable HTTP im Docker-Container laufen.
Implementierung, Architektur, Dockerfile, Konfiguration und gezielter Live-Test:
[mcp/crossref/README.md](mcp/crossref/README.md).

## 11. Agententeam und externer A2A-Critique-Agent

Use Case: Eine quellenbasierte Zusammenfassung erstellen und danach unabhängig
auf Zahlenfehler, ausgelassene Einschränkungen, Vollständigkeit und Verständlichkeit
prüfen lassen. Der bestehende Summarizer-Eintrag ist jetzt ein Team:

```text
SequentialAgent("summarizer_agent")
  1. LlmAgent("summary_writer") -> Zusammenfassung, output_key="summary_draft"
  2. CritiqueStep("quality_review") -> RemoteA2aAgent -> externer Critic
```

Die Reihenfolge ist deterministisch, die Textgenerierung nicht. Ein Parallel-Workflow
wäre ungeeignet, weil der Reviewer die fertige Zusammenfassung benötigt. Es gibt keine
automatische Überarbeitungsschleife: Zusammenfassung und Kritik bleiben getrennt
sichtbar und prüfbar. `SequentialAgent` ist in der installierten ADK-Version 2.16
weiterhin funktionsfähig, aber zugunsten der neueren Workflow-API als deprecated
markiert; ein späteres ADK-Upgrade sollte diese Orchestrierung migrieren.

### Implementierung

- `app/agent_repo/summarizer_agent/agent.py`: Writer und sequenzielles Team.
- `critique_step.py` daneben: nimmt nur die finale Writer-Antwort der aktuellen
  Invocation; keine alte Zusammenfassung aus dem State. Packt aktuelle Benutzernachricht,
  Tool-Ergebnisse und ausdrücklich angehängte PDFs in eine A2A-Nachricht. Private GCS-
  URLs werden nicht weitergereicht, aktuelle PDF-Artefakte werden als Bytes geladen.
  Ältere Gesprächsinhalte und beliebiger Session-State werden nicht übertragen.
- `external_agents/critic/critic_server.py`: eigenständiger `LlmAgent` ohne Tools,
  eigener Prompt, eigener Runner/Session-Kontext hinter `to_a2a(...)`.
- `app/ui/js/chat.js`: getrennte Nachrichtenblasen je Autor; die Kritik überschreibt
  nicht mehr die Zusammenfassung.
- Das Team hat 210 Sekunden Gesamtbudget, der Review-Schritt maximal 100 Sekunden.
  Bei Review-Ausfall bleibt die Zusammenfassung erhalten und wird ausdrücklich als
  nicht extern geprüft gekennzeichnet. Andere Agenten behalten 90 Sekunden.

### A2A Python Library: Verantwortlichkeiten

Das installierte Paket heißt `a2a-sdk` (0.3.26), der Import-Namespace `a2a`.
Es stellt Protokolltypen wie AgentCard, Message, Task und Artifact sowie Client-
und Server-Bausteine bereit. Es ist selbst kein LLM und kein Modellanbieter.
ADKs `to_a2a` verbindet den ADK-Runner mit dem A2A-Server; `RemoteA2aAgent`
übersetzt zwischen ADK-Events und externen A2A-Nachrichten.

1. Agent Card unter `/.well-known/agent-card.json` beschreibt Fähigkeiten,
   Endpoint und Authentifizierung.
2. Der Client sendet Nachrichten über A2A JSON-RPC/HTTP; Streaming wird unterstützt.
3. Der externe Agent bearbeitet die Aufgabe mit seinem eigenen Modellaufruf.
4. Ergebnisse werden als Protokollnachrichten/Task-Artefakte zurückgegeben und von
   ADK wieder in Events umgewandelt. A2A-Artefakte sind Protokoll-Ergebnisse, nicht
   automatisch Dateien in unserem GCS Artifact Service.

MCP verbindet den Summarizer mit konkreten Datenoperationen (Crossref). A2A delegiert
hier eine Bewertungsaufgabe an einen eigenständigen Agenten. Ein interner AgentTool-
Aufruf ist wiederum noch keine externe A2A-Kommunikation.

### Docker, Konfiguration und Hugging Face

```powershell
docker build -t cas-summary-critic external_agents/critic
.\.venv\Scripts\python.exe -m scripts.start_local_critic
```

Der lokale Container `cas-summary-critic` bindet `127.0.0.1:8002` an Containerport
7860. Bestehende ADC werden nur lokal read-only gemountet, niemals ins Image kopiert.
Das Startskript erzeugt bei Bedarf `CRITIC_SHARED_TOKEN` in der ignorierten `.env`.
`X-Critic-Key` wird tatsächlich vom Server geprüft; ein Auth-Hinweis in der Agent Card
allein würde nichts absichern. `/health` und die Agent Card bleiben lesbar.

Für Hugging Face ist `external_agents/critic/` ein eigenständiges Docker-Space-Bundle
mit README-YAML (`sdk: docker`, `app_port: 7860`). Nach Bereitstellung der benötigten
Secrets kann `scripts/deploy_critic_hf.py USER/SPACE` ausschließlich diese Dateien
hochladen. Der Space wird privat angelegt; `HF_TOKEN` benötigt Schreibrechte.
`GOOGLE_API_KEY` und `CRITIC_SHARED_TOKEN` werden als Space-Secrets gesetzt, nicht als
Repository-Dateien. `PUBLIC_AGENT_URL` muss die echte HTTPS-Adresse des Space sein,
damit dessen Agent Card keinen localhost-Endpunkt veröffentlicht.

Nach erfolgreichem Cloud-Test wird lokal `CRITIC_AGENT_CARD_URL` auf die Space-Card
gesetzt. Bei einem privaten Space ist zusätzlich `CRITIC_HF_TOKEN` nötig. Die lokale
Google-ADC-Datei wird nie zu Hugging Face übertragen. Der Remote-Agent verwendet dort
die Gemini Developer API; Modellberechtigung/Billing müssen für diesen API-Key passen.
Solange HF-Zugang/Modell-Key fehlen, bleibt die lokale Docker-Verbindung aktiv.

### Evaluation und Grenzen

`python -m scripts.check_a2a_team` prüft Agent Card, Ablehnung ohne Auth, eine absichtlich
falsche Zusammenfassung und anschließend den echten Writer->A2A-Reviewer-Ablauf.
`tests/test_critique_packet.py` prüft, dass ältere Tool-Daten nicht übertragen werden
und begrenzte Quellenlänge offengelegt wird. Die Review-Prompts unterscheiden
Originalquelle, Abstract, sekundäre Web-Tool-Antwort und fehlende Belege.

Dies ist ein unabhängiger Agentenaufruf, keine unabhängige Wahrheitsinstanz: Beide
Agenten können denselben Modelltyp nutzen und gemeinsame Fehler machen. Quellen-
weitergabe an den konfigurierten externen Dienst ist Teil des Review-Workflows;
bei einem gehosteten Space verlassen aktuelle Texte/PDFs dafür den lokalen Rechner.
Harte Zugriffskontrolle, begrenzte Inputs und explizite Prüfgrenzen ergänzen die
Prompt-Regeln; Prompt-Regeln allein garantieren keine Abwehr von Prompt Injection.

Referenzen: https://adk.dev/a2a/quickstart-exposing/,
https://github.com/a2aproject/a2a-python und
https://huggingface.co/docs/hub/spaces-sdks-docker.

Verifiziert am 04.12.2026: Critique-Container gebaut und gestartet, Agent Card abrufbar,
unautorisierter RPC mit 401 abgewiesen. Der echte Critic erkannte 400 statt 40 Tickets,
den fälschlich beschlossenen Rollout und eine fehlende Zeitangabe. Anschließend lief
der echte sequenzielle Writer->A2A-Reviewer-Test erfolgreich. 18 automatisierte Tests
für Uploads und Review-Pakete bestanden. Hugging Face ist vorbereitet, aber mangels
HF-Token und Gemini-Developer-API-Key zunächst noch nicht deployed.

Aktualisierung: Zugangsdaten wurden anschließend bereitgestellt. Hugging Face lehnte
das Erstellen des Docker Space mit HTTP 402 ab (PRO erforderlich). Auf Benutzerwunsch
wird das HF-Deployment deshalb ausgelassen. Der externe A2A-Agent bleibt im lokalen
Docker-Container aktiv; die HF-Deployment-Dateien bleiben als vorbereitetes Beispiel.

## Memory, artifacts and RAG

The Runner receives VertexAiMemoryBankService and GcsArtifactService. The writer exposes `memorize_session` (ToolContext.add_session_to_memory) and ADK `load_memory`. Ingestion is asynchronous: submission does not guarantee immediate retrieval. Memory is scoped by application/user, while the local conversation itself remains in memory. Project-scoped Vertex authentication uses ADC, preventing a separate AI Studio key from selecting Express Mode accidentally.

`save_markdown_artifact` and `save_pdf_artifact` create ADK Parts and call ToolContext.save_artifact. GCS handles versions and session scoping; ADK load_artifacts loads them back. PDF generation uses fpdf2 with bundled licensed Vera fonts. Names and content sizes are validated. Unsupported font characters return an explicit error. Exports contain the writer's draft, not a merged or approved critique.

`search_knowledge` is a custom async tool around Vertex RAG retrieve_contexts. The seed script uploads three explicitly fictional source documents, imports them into the corpus, and records its resource name in local configuration. Retrieved passages retain source references for citations. RAG retrieves document evidence; Memory Bank extracts reusable user context; artifacts persist exact files. These services solve different problems.

Live checks verified GCS Markdown/PDF save, versioning and reload; Memory Bank extraction and retrieval; and retrieval of the Borealis pilot from the seeded corpus. No final assignment requirements are inferred from these exercises.


## Current update: four-agent pipeline

This section supersedes the earlier two-role team and draft-export descriptions.
Three local LlmAgents (research_analyst, summary_writer, final_editor) and one external LlmAgent (external_critic) form a fixed sequence. The researcher owns web/MCP/RAG/memory retrieval, the writer drafts, the external critic evaluates the source packet, and the editor applies supported corrections. Export and explicit memory submission happen only in the editor stage. The A2A adapter stores the current review in quality_review; output_key stores research_brief, summary_draft and final_summary. A before-agent callback clears these fields for each invocation, including a default unavailable-review marker. One revision pass is performed; no claim of independent approval of the revision is made. The team request timeout is 330 seconds to accommodate the four stages.
