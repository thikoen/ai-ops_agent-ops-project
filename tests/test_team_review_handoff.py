"""The editor must receive only the current review, including on remote failure."""
from types import SimpleNamespace

import pytest
from google.adk.events import Event
from google.genai.types import Content, Part

from app.agent_repo.summarizer_agent.agent import reset_turn_outputs
from app.agent_repo.summarizer_agent import critique_step


@pytest.mark.asyncio
@pytest.mark.parametrize('fails', [False, True])
async def test_current_review_replaces_old_review_or_stays_unavailable(monkeypatch, fails):
    state = {'quality_review': 'OLD APPROVAL', 'summary_draft': 'OLD DRAFT'}
    reset_turn_outputs(SimpleNamespace(state=state))
    draft = Event(author='summary_writer', invocation_id='current',
                  content=Content(role='model', parts=[Part(text='40 tickets; no rollout.')]))
    ctx = SimpleNamespace(invocation_id='current', user_content=Content(parts=[Part(text='40 tickets')]),
                          artifact_service=None, session=SimpleNamespace(events=[draft]))

    class Remote:
        def __init__(self, **kwargs):
            pass

        async def run_async(self, ctx):
            if fails:
                raise RuntimeError('Remote unavailable')
            yield Event(author='external_critic', invocation_id='current',
                        content=Content(role='model', parts=[Part(text='CURRENT REVIEW')]))

    monkeypatch.setattr(critique_step, 'RemoteA2aAgent', Remote)
    async for event in critique_step.CritiqueStep(name='quality_review')._run_async_impl(ctx):
        state.update(event.actions.state_delta)
    assert 'OLD' not in state['quality_review']
    assert state['quality_review'] == ('External review unavailable for this turn.' if fails else 'CURRENT REVIEW')
