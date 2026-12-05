param(
    [string]$Model
)

$ErrorActionPreference = 'Stop'
Push-Location (Split-Path -Parent $PSScriptRoot)
try {
    $testCode = @"
from pathlib import Path
import re
import sys
from time import perf_counter

from openai import APIError
from sparkprompt.live_exercise import coach_live_attempt, generate_live_exercise, generate_reference
from sparkprompt.providers import OpenAIProvider, PROVIDER_DEFAULTS, ProviderName

env_file = Path(".env")
if not env_file.is_file():
    sys.exit("Missing .env in the SparkPrompt project root.")
match = re.search(
    r"(?m)^[ \t]*(?:export[ \t]+)?OPENAI_API_KEY[ \t]*[:=][ \t]*([^\r\n]+)",
    env_file.read_text(encoding="utf-8-sig"),
)
if not match:
    sys.exit("Missing OPENAI_API_KEY entry in .env.")
key = match.group(1).split("#", 1)[0].strip().strip(chr(34) + chr(39))
if not key:
    sys.exit("OPENAI_API_KEY is empty.")

model = (sys.argv[1] if len(sys.argv) > 1 else "") or PROVIDER_DEFAULTS[ProviderName.OPENAI].model

class MeasuredProvider(OpenAIProvider):
    calls = 0

    def generate(self, prompt: str) -> str:
        self.calls += 1
        start = perf_counter()
        output = super().generate(prompt)
        print(f"Provider call {self.calls}: {perf_counter() - start:.2f}s", flush=True)
        return output

def show(label: str, text: str) -> None:
    if not text.strip():
        raise ValueError(f"{label} was empty.")
    print(f"\n--- {label} ---\n{text}", flush=True)

print(f"Testing OpenAI model {model}", flush=True)
try:
    provider = MeasuredProvider(key, model=model)
    exercise = generate_live_exercise(
        provider, "Museum visitor services",
        "Plan a family visit using current opening hours and accessibility information"
    )
    generation_calls = provider.calls
    if generation_calls not in (1, 2):
        raise RuntimeError("Expected one generation call with at most one format retry.")
    show("Exercise", exercise.task)
    print(f"Exercise source budget: {exercise.source_budget}", flush=True)
    for index, source in enumerate(exercise.sources, start=1):
        show(f"Available source {index}", source)

    attempts = (
        ("Answer the task briefly.", ()),
        ("Answer using the selected evidence. Cite source numbers and flag missing facts.", tuple(range(exercise.source_budget))),
    )
    for index, (draft, selected) in enumerate(attempts, start=1):
        payload = exercise.model_input(draft, selected)
        show(f"Attempt {index} exact input", payload)
        result = provider.generate(payload)
        show(f"Attempt {index} model output", result)
        feedback = coach_live_attempt(provider, exercise, payload, result, selected)
        for criterion in ("Relevance", "Clarity", "Completeness"):
            if f"**{criterion}:**" not in feedback:
                raise RuntimeError(f"Attempt {index} is missing {criterion}.")
        if not re.search(r"\*\*Overall score: (?:10|[0-9])/10\*\*", feedback):
            raise RuntimeError(f"Attempt {index} is missing a valid score.")
        show(f"Attempt {index} coaching", feedback)

    if provider.calls != generation_calls + 4:
        raise RuntimeError("Expected two calls per attempt after exercise generation.")
    reference = generate_reference(provider, exercise)
    show("Recommended sources", ", ".join(str(i + 1) for i in reference.selected) or "None")
    show("Revealed reference input", exercise.model_input(reference.instructions, reference.selected))
    if provider.calls - generation_calls not in (5, 6):
        raise RuntimeError("Expected one reference call, with one optional format retry.")
except APIError as error:
    status = getattr(error, "status_code", None)
    sys.exit(f"OpenAI request failed: {type(error).__name__} (HTTP {status or 'unavailable'}).")
except (ValueError, RuntimeError) as error:
    sys.exit(f"Smoke test failed: {error}")

print(f"\nPASS: generated exercise, two complete rubrics, and on-demand reference ({provider.calls} calls).")
"@
    $arguments = @('run', '--locked', 'python', '-')
    if ($Model) { $arguments += $Model }
    $testCode | & uv @arguments
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
} finally {
    Pop-Location
}
