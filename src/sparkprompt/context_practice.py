from sparkprompt.live_exercise import LiveExercise

WORKED_EXERCISE = LiveExercise(
    task="Can I export my workspace on the Basic plan?",
    sources=(
        "Current product policy: Basic workspaces cannot export data.",
        "Account lookup: This workspace is on Basic.",
        "Archived FAQ: All plans can export data.",
        "Earlier conversation: The user asked where dashboard settings moved.",
    ),
    source_budget=2,
)
