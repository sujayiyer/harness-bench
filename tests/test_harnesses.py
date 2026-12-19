"""All three harnesses solve a sample of tasks end to end with the fake (oracle-replay) model."""

import pytest

from bench.harnesses import HARNESSES
from bench.models import get_spec, make_chat_model
from bench.runner import grade_result
from bench.tasks import get_task

SAMPLE = ["math-05", "hop-03", "data-10", "plan-05", "plan-06", "restraint-04"]


@pytest.mark.parametrize("harness", sorted(HARNESSES))
@pytest.mark.parametrize("task_id", SAMPLE)
def test_fake_model_passes(harness, task_id):
    spec, task = get_spec("fake-oracle"), get_task(task_id)
    result = HARNESSES[harness](task, spec, make_chat_model(spec, 0), 0)
    assert result.status == "ok" and grade_result(task, result)["passed"], result.answer
