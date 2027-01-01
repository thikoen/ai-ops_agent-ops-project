"""Build the two images and deploy to a prepared, private Cloud Run project."""
from pathlib import Path
import os
import shutil
import subprocess
import tempfile
from uuid import uuid4

from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]
settings = {**dotenv_values(ROOT / ".env"), **os.environ}
project = settings["GOOGLE_CLOUD_PROJECT"]
region = "europe-west3"
account = f"cas-agent-ops@{project}.iam.gserviceaccount.com"
registry = f"{region}-docker.pkg.dev/{project}/agent-ops"
secret = "CRITIC_SHARED_TOKEN=cas-critic-token:latest"


def gcloud(*args):
    return subprocess.check_output(
        [shutil.which("gcloud"), *args, "--project", project, "--quiet"],
        cwd=ROOT, text=True,
    ).strip()


def main():
    for key in ("GOOGLE_CLOUD_STORAGE_BUCKET", "AGENT_ENGINE_ID", "RAG_CORPUS"):
        if not settings.get(key):
            raise SystemExit(f"Set {key} before deploying.")
    number = gcloud("projects", "describe", project, "--format=value(projectNumber)")
    url = f"https://cas-critic-{number}.{region}.run.app"
    image = f"{registry}/critic:{uuid4().hex}"
    gcloud("builds", "submit", "external_agents/critic", "--region", region, "--tag", image)
    gcloud("run", "deploy", "cas-critic", "--region", region, "--image", image,
           "--service-account", account, "--port", "7860", "--memory", "1Gi",
           "--max-instances", "2", "--timeout", "180", "--no-allow-unauthenticated",
           "--set-secrets", secret, "--set-env-vars",
           f"PUBLIC_AGENT_URL={url},GOOGLE_CLOUD_PROJECT={project},GOOGLE_CLOUD_LOCATION={region},"
           "GOOGLE_GENAI_USE_VERTEXAI=true,GOOGLE_GENAI_USE_ENTERPRISE=true")
    gcloud("run", "services", "add-iam-policy-binding", "cas-critic", "--region", region,
           "--member", f"serviceAccount:{account}", "--role", "roles/run.invoker")
    audience = gcloud("run", "services", "describe", "cas-critic", "--region", region,
                      "--format=value(status.url)")
    build = gcloud("builds", "submit", ".", "--region", region, "--config",
                   "deploy/cloudbuild.yaml", "--suppress-logs", "--format=value(id)").splitlines()[-1]
    template = (ROOT / "deploy/service.yaml").read_text()
    for key, value in {
        "PROJECT_ID": project, "BUILD_TAG": build, "BUCKET_NAME": settings["GOOGLE_CLOUD_STORAGE_BUCKET"],
        "CORPUS_NAME": settings["RAG_CORPUS"], "ENGINE_NUMBER": settings["AGENT_ENGINE_ID"],
        "CRITIC_URL": url, "CRITIC_CANONICAL_URL": audience,
    }.items():
        template = template.replace(key, value)
    with tempfile.TemporaryDirectory() as tmp:
        manifest = Path(tmp) / "service.yaml"
        manifest.write_text(template, encoding="utf-8")
        gcloud("run", "services", "replace", str(manifest), "--region", region)
    print(gcloud("run", "services", "describe", "agentic-ai-engineering",
                 "--region", region, "--format=value(status.url)"))


if __name__ == "__main__":
    main()
