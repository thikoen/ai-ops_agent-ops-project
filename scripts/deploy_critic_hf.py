"""Deploy ONLY the critic bundle to a new private Docker Space.

Run: uv run --with huggingface-hub python -m scripts.deploy_critic_hf USER/SPACE
Requires HF_TOKEN, GOOGLE_API_KEY and CRITIC_SHARED_TOKEN in the local .env.
"""

from pathlib import Path
import sys

from dotenv import dotenv_values
from huggingface_hub import HfApi

root = Path(__file__).resolve().parents[1]
settings = dotenv_values(root / ".env")
required = ["HF_TOKEN", "GOOGLE_API_KEY", "CRITIC_SHARED_TOKEN"]
missing = [key for key in required if not settings.get(key)]
if missing:
    raise SystemExit("Missing .env settings (do not paste secrets into chat): " + ", ".join(missing))
if len(sys.argv) != 2 or sys.argv[1].count("/") != 1:
    raise SystemExit("Supply USER/SPACE as the only argument.")
repo_id = sys.argv[1]
api = HfApi(token=settings["HF_TOKEN"])
# Refuse to overwrite an existing Space: a target with unrelated content may exist.
api.create_repo(repo_id=repo_id, repo_type="space", space_sdk="docker", private=True)
info = api.space_info(repo_id)
host = info.host
if not host:
    raise SystemExit("Space created but has no host yet. Inspect it before continuing.")
public_url = host if host.startswith("https://") else "https://" + host
for key in ["GOOGLE_API_KEY", "CRITIC_SHARED_TOKEN"]:
    api.add_space_secret(repo_id, key=key, value=settings[key])
for key, value in {
    "PUBLIC_AGENT_URL": public_url.rstrip("/") + "/",
    "CRITIC_MODEL": settings.get("CRITIC_MODEL", "gemini-3.5-flash"),
    "GOOGLE_GENAI_USE_VERTEXAI": "false",
    "GOOGLE_GENAI_USE_ENTERPRISE": "false",
}.items():
    api.add_space_variable(repo_id, key=key, value=value)
api.upload_folder(
    repo_id=repo_id, repo_type="space", folder_path=str(root / "external_agents/critic"),
    allow_patterns=["critic_server.py", "Dockerfile", "requirements.txt", "README.md", ".dockerignore"],
    commit_message="Deploy authenticated external summary critic via A2A",
)
print("Uploaded critic to https://huggingface.co/spaces/" + repo_id)
print("After build/health verification, configure CRITIC_AGENT_CARD_URL=" + public_url.rstrip("/") + "/.well-known/agent-card.json")
print("For a private Space, set CRITIC_HF_TOKEN locally to a token with read access, then restart the chat.")
