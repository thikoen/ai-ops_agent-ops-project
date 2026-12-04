"""Start the local A2A container using existing ADC, without baking credentials in."""

import os
from pathlib import Path
import secrets
import subprocess

from dotenv import dotenv_values, set_key

root = Path(__file__).resolve().parents[1]
settings = dotenv_values(root / ".env")
token = settings.get("CRITIC_SHARED_TOKEN") or secrets.token_urlsafe(32)
set_key(root / ".env", "CRITIC_SHARED_TOKEN", token)
set_key(root / ".env", "CRITIC_AGENT_CARD_URL", "http://127.0.0.1:8002/.well-known/agent-card.json")
adc = Path(os.environ["APPDATA"]) / "gcloud/application_default_credentials.json"
if not adc.exists():
    raise SystemExit("Local ADC missing; run gcloud auth application-default login first.")
env = dict(os.environ, CRITIC_SHARED_TOKEN=token)
args = ["docker", "run", "-d", "--name", "cas-summary-critic", "--restart", "unless-stopped",
        "-p", "127.0.0.1:8002:7860", "--mount", f"type=bind,source={adc},target=/run/google/adc.json,readonly",
        "-e", "CRITIC_SHARED_TOKEN", "-e", "GOOGLE_APPLICATION_CREDENTIALS=/run/google/adc.json",
        "-e", "GOOGLE_GENAI_USE_VERTEXAI=true", "-e", "GOOGLE_GENAI_USE_ENTERPRISE=true",
        "-e", "GOOGLE_CLOUD_PROJECT=" + settings["GOOGLE_CLOUD_PROJECT"],
        "-e", "GOOGLE_CLOUD_LOCATION=" + settings.get("GOOGLE_CLOUD_LOCATION", "europe-west3"),
        "-e", "PUBLIC_AGENT_URL=http://127.0.0.1:8002/", "cas-summary-critic"]
subprocess.run(args, env=env, check=True)
print("Critic configured on localhost:8002; credentials mounted read-only, never copied into image.")
