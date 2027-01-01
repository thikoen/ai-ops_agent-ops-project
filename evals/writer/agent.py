"""Evaluate the deployed writer configuration in isolation from research and A2A."""
from app.agent_repo.summarizer_agent.agent import summary_writer

root_agent = summary_writer.clone()
