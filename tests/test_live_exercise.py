import json
from unittest.mock import Mock

import pytest

from sparkprompt.live_exercise import (
    LiveExercise,
    coach_live_attempt,
    generate_live_exercise,
    generate_reference,
)

EXERCISE = LiveExercise(
    "Plan a museum visit.",
    ("Current hours", "Old hours", "Accessibility guide", "Cafe menu"),
    2,
)


def test_coach_distinguishes_selected_context_from_full_pool() -> None:
    provider = Mock()
    provider.generate.return_value = json.dumps(
        {
            "relevance": "Current hours",
            "clarity": "Clear",
            "completeness": "Access unknown",
            "score": 6,
        }
    )
    selected = (0,)
    feedback = coach_live_attempt(
        provider,
        EXERCISE,
        EXERCISE.model_input("Flag gaps.", selected),
        "Accessibility is unverified.",
        selected,
    )
    prompt = provider.generate.call_args.args[0]
    rules, raw_data = prompt.split("\n", maxsplit=1)
    data = json.loads(raw_data)
    assert "Credit correct abstention" in rules
    assert data["selected_source_numbers"] == [1]
    assert "Accessibility guide" not in data["model_input"]
    assert data["source_pool"]["3"] == "Accessibility guide"
    assert "**Completeness:** Access unknown" in feedback
    assert "**Overall score: 6/10**" in feedback


def test_reference_has_two_sources_and_input_omits_distractors() -> None:
    provider = Mock()
    provider.generate.return_value = (
        '{"instructions":"Cite the hours and access.","source_numbers":[1,3]}'
    )
    reference = generate_reference(provider, EXERCISE)
    result = EXERCISE.model_input(reference.instructions, reference.selected)
    assert reference.selected == (0, 2)
    assert "Current hours" in result and "Accessibility guide" in result
    assert "Old hours" not in result and "Cafe menu" not in result


@pytest.mark.parametrize("numbers", [[1, 1], [1, 3, 4], [1, 5], [True, 3]])
def test_reference_rejects_invalid_source_pairs(numbers: list[int]) -> None:
    provider = Mock()
    provider.generate.return_value = json.dumps(
        {"instructions": "Cite the evidence.", "source_numbers": numbers}
    )
    with pytest.raises(ValueError, match="Invalid reference"):
        generate_reference(provider, EXERCISE)


def test_reference_retries_invalid_format_once() -> None:
    provider = Mock()
    provider.generate.side_effect = [
        "Sources 1 and 3",
        '{"instructions":"Cite both sources.","source_numbers":[1,3]}',
    ]
    assert generate_reference(provider, EXERCISE).selected == (0, 2)
    assert provider.generate.call_count == 2
    assert "not valid JSON" in provider.generate.call_args.args[0]


@pytest.mark.parametrize(("budget", "numbers"), [(1, []), (2, [3]), (3, [1, 2, 3])])
def test_reference_can_use_any_number_of_sources_within_budget(
    budget: int, numbers: list[int]
) -> None:
    provider = Mock()
    exercise = LiveExercise(EXERCISE.task, EXERCISE.sources, budget)
    provider.generate.return_value = json.dumps(
        {"instructions": "Use relevant evidence.", "source_numbers": numbers}
    )
    reference = generate_reference(provider, exercise)
    assert reference.selected == tuple(number - 1 for number in numbers)


def test_exercise_retries_invalid_budget_without_fixing_it_to_two() -> None:
    provider = Mock()
    payload = {"task": "Plan a visit", "sources": list(EXERCISE.sources), "source_budget": 4}
    provider.generate.side_effect = [
        json.dumps(payload),
        json.dumps({**payload, "source_budget": 3}),
    ]
    exercise = generate_live_exercise(provider, "Museums", "Choose evidence")
    assert exercise.source_budget == 3
    assert provider.generate.call_count == 2
    assert "source count minus 1" in provider.generate.call_args.args[0]


def test_generated_source_prefixes_are_removed_before_numbering() -> None:
    provider = Mock()
    provider.generate.return_value = json.dumps(
        {
            "task": "Plan a visit.",
            "sources": ["C: Museum hours", "Source A: Access guide", "9. Archived FAQ"],
            "source_budget": 2,
        }
    )
    exercise = generate_live_exercise(provider, "Museums", "Citations")
    assert exercise.sources == ("Museum hours", "Access guide", "Archived FAQ")
    model_input = exercise.model_input("Plan the visit.", (1,))
    assert "[2] Access guide" in model_input
    assert "Source A:" not in model_input
