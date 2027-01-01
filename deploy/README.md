# Cloud Run deployment

This course demo runs in europe-west3. The chat and A2A critic are separate IAM-protected services. Cloud Run replaces Hugging Face Spaces for the critic because the account required a paid plan. The local Docker setup remains available.

The slide's public invoker binding is deliberately omitted. The prototype uses a fixed demo identity and shares conversation state per agent within each process. Keep access restricted to a single trusted tester. Session affinity is best effort. Vertex stores sessions, but the current session ID lookup is process-local. A reconnect to another instance can start a new conversation. Public use requires real user isolation, shared session lookup and access controls on corpus management and downloads.

## Reproduce in a prepared project

1. Configure the root environment as in the main README. Set GOOGLE_CLOUD_PROJECT, GOOGLE_CLOUD_STORAGE_BUCKET, AGENT_ENGINE_ID (numeric) and RAG_CORPUS (full resource name). Use a project with billing, Cloud Run, Cloud Build, Artifact Registry, Secret Manager, IAM, Storage, Vertex AI, Cloud Resource Manager, Logging, Monitoring, Telemetry and Trace enabled.
2. Create the Docker repository `agent-ops` in europe-west3. Grant the project's Cloud Build execution identity Artifact Registry Writer on that repository, Storage Object User on the build staging bucket and Logs Writer on the project. The caller needs build, deploy, service IAM and service-account impersonation permissions.
3. Create the runtime service account `cas-agent-ops`. Grant Vertex AI User, Service Usage Consumer and Cloud Trace Agent in the project, Storage Object User on the application bucket and Secret Accessor on a random shared secret named `cas-critic-token`. Keep the secret in Secret Manager. The course starter's broad IAM setup script is not required.
4. From the repo root run `uv run python deploy/release.py`. The script builds the critic, deploys it, grants its invoker role to the runtime identity, builds the chat and renders service.yaml with the resulting image tag. Use a fresh service or check existing IAM bindings first, as replacing a manifest preserves existing service IAM.
5. For the deployed chat run `gcloud run services proxy agentic-ai-engineering --region=europe-west3 --port=8081` with the correct gcloud project and an authorized account. Open http://localhost:8081. The standard local development server uses port 8000.

The deterministic critic URL is used for discovery. The canonical status.url is the audience for the Google identity token. The critic additionally validates the shared X-Critic-Key header. Crossref runs via MCP stdio inside the chat container when CROSSREF_MCP_URL is unset. Neither image contains local ADC files.

## Operational checks

The chat scales from 0 to 3 instances with concurrency 8 and a 600-second request timeout. The critic scales to 2 instances. The application limits team turns to 330 seconds. Ten concurrent WebSocket handshakes triggered two additional instances. The first burst had a capacity timeout (HTTP 500). On repeat all ten received agent_ready. This checks connection scaling only.

Unauthenticated chat access returned 403. Authenticated health returned 200. A synthetic WebSocket turn returned research, draft, external critique and final edit in sequence. Cloud Logging showed agent events and autoscaling. Cloud Monitoring returned request counts for both services. Cloud Trace showed HTTP and WebSocket spans. Admin Activity audit logs recorded service creation, revision replacement and IAM changes. Full session state is excluded from the application session summary log.

Use Logs Explorer with `resource.type="cloud_run_revision"`, Metrics Explorer with `run.googleapis.com/request_count`, and Trace Explorer for the WebSocket request. For admin changes filter by `protoPayload.serviceName="run.googleapis.com"` in the activity audit log.
