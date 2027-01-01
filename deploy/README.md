# Cloud Run

Chat and critic run separately in europe-west3. The critic uses Cloud Run instead of Hugging Face Spaces because the account required a paid plan. Both services require IAM because the demo shares one user identity. The public invoker step was omitted.

Run `uv run python deploy/release.py` in a prepared project. Set the project, bucket, AGENT_ENGINE_ID and RAG_CORPUS in .env. The script expects the agent-ops Docker repository, cas-agent-ops runtime account and cas-critic-token in Secret Manager. Build permissions cover staging, image pushes and logging. Runtime permissions cover Vertex AI, bucket objects, trace export, service usage and secret access.

For local access run `gcloud run services proxy agentic-ai-engineering --region=europe-west3 --port=8081`.

The live test reached all four agents. Logs, request metrics, WebSocket traces and audit events were verified. With 0–3 instances and concurrency 8, ten connections triggered scale-out. One cold-start request timed out. All ten connected on retry. Session lookup remains instance-local.
