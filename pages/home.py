import streamlit as st

from sparkprompt.context_practice import WORKED_EXERCISE
from sparkprompt.live_exercise import (
    LiveExercise,
    coach_live_attempt,
    generate_live_exercise,
    generate_reference,
)
from sparkprompt.providers import PROVIDER_DEFAULTS, ProviderName, TextProvider, create_provider


def render_practice() -> None:
    st.title("Worked Example")
    exercise = WORKED_EXERCISE
    first_input = exercise.model_input("Tell the customer whether they can export.", (2,))
    revised_input = exercise.model_input(
        "Answer using the current policy and verified workspace plan. Cite both sources. "
        "If the plan is unverified, ask for clarification.",
        (0, 1),
    )
    with st.chat_message("assistant"):
        st.markdown(f"**Exercise:** {exercise.task}")
        st.caption(f"Source budget: {exercise.source_budget}.")
        st.caption("This walkthrough is prewritten. Live mode lets you make your own selections.")
        with st.expander("Available sources for this exercise"):
            for number, source in enumerate(exercise.sources, start=1):
                st.text(f"[{number}] {source}")

    with st.chat_message("user"):
        st.markdown("**First attempt**")
        st.caption("Selected source: [3]")
        with st.expander("See what your prompt sent to the model"):
            st.code(first_input, language=None)
    with st.chat_message("assistant"):
        st.markdown("**Answer from your prompt**")
        st.markdown("Yes. The FAQ says all plans can export. [3]")
        st.markdown("**Feedback on your prompt and sources**")
        st.markdown(
            "**Relevance:** The draft asks the right question, but uses an archived FAQ.\n\n"
            "**Clarity:** It gives no rule for handling conflicting policy.\n\n"
            "**Completeness:** It leaves out the current policy and verified workspace plan.\n\n"
            "**Overall score: 3/10**"
        )

    with st.expander("Reveal the revised prompt, sources, and feedback"):
        st.caption("Selected sources: [1] and [2]")
        st.code(revised_input, language=None)
        st.markdown("**Answer from your prompt**")
        st.markdown(
            "No. The account lookup confirms this workspace is on Basic. [2] "
            "The current product policy excludes exports on Basic. [1]"
        )
        st.markdown("**Feedback on your prompt and sources**")
        st.markdown(
            "**Relevance:** The selected sources directly establish the plan and export rule.\n\n"
            "**Clarity:** The instructions specify which evidence to use and how to cite it.\n\n"
            "**Completeness:** The draft covers the decision, supporting evidence, and "
            "what to do if the plan cannot be verified.\n\n"
            "**Overall score: 9/10**"
        )


def render_live_chat(exercise: LiveExercise, provider: TextProvider):
    state = st.session_state
    turns = state.setdefault("sparkprompt_turns", [])
    with st.chat_message("assistant"):
        st.text(exercise.task)
        st.caption(
            f"Source budget: {exercise.source_budget}. "
            "Write instructions and select relevant evidence."
        )

    for draft, _, model_input, result, feedback in turns:
        with st.chat_message("user"):
            st.text(draft)
            with st.expander("See what your prompt sent to the model"):
                st.code(model_input, language=None)
        with st.chat_message("assistant"):
            st.markdown("**Answer from your prompt**")
            st.markdown(result)
            st.markdown("**Feedback on your prompt and sources**")
            st.markdown(feedback)

    if len(turns) == 1:
        st.caption("Revise your instructions or source choices to unlock the example prompt.")
    if len(turns) >= 2:
        st.markdown("**Compare answers before and after revision**")
        first, latest = st.columns(2)
        for column, label, turn in (
            (first, "First attempt", turns[0]),
            (latest, "Latest revision", turns[-1]),
        ):
            with column:
                st.markdown(f"**{label}**")
                st.caption("Sources: " + (", ".join(str(i + 1) for i in turn[1]) or "None"))
                st.markdown(turn[3])

        if st.button("Reveal an example prompt and source selection"):
            try:
                state.sparkprompt_reference = generate_reference(provider, exercise)
            except Exception:
                st.error(
                    "Could not generate a reference. Check the key, model, connection, and quota."
                )
        if reference := state.get("sparkprompt_reference"):
            with st.expander(
                "Example prompt, recommended sources, and your revision feedback", expanded=True
            ):
                st.caption(
                    "Recommended sources: "
                    + (", ".join(str(i + 1) for i in reference.selected) or "None")
                )
                st.code(
                    exercise.model_input(reference.instructions, reference.selected), language=None
                )
                st.markdown(turns[-1][4])

    with st.expander("Available sources for this exercise", expanded=True):
        for index, source in enumerate(exercise.sources, start=1):
            st.text(f"[{index}] {source}")
    selected = tuple(
        sorted(
            st.multiselect(
                "Choose sources to include with your prompt",
                list(range(len(exercise.sources))),
                format_func=lambda index: f"[{index + 1}]",
                max_selections=exercise.source_budget,
                key="sparkprompt_live_sources",
            )
        )
    )
    with st.expander("Preview the sources your prompt will use"):
        st.code(exercise.model_input("", selected), language=None)

    placeholder = (
        "Write instructions for the AI to complete the task"
        if not turns
        else "Submit revised instructions or update your sources"
    )
    if draft := st.chat_input(placeholder, max_chars=8_000):
        draft = draft.strip()
        if not draft or (turns and (draft, selected) == turns[-1][:2]):
            st.warning("Enter instructions and change your draft or sources before sending.")
            return
        model_input = exercise.model_input(draft, selected)
        try:
            with st.spinner("Running your prompt and reviewing the result..."):
                result = provider.generate(model_input)
                feedback = coach_live_attempt(provider, exercise, model_input, result, selected)
        except Exception:
            st.error("Could not complete the attempt. Check the key, model, connection, and quota.")
            st.code(draft, language=None)
            return
        turns.append((draft, selected, model_input, result, feedback))
        state.pop("sparkprompt_reference", None)
        st.rerun()


def home():
    st.title("SparkPrompt")
    st.write(
        "Write a prompt, choose your sources, and see the answer it produces. "
        "Use the feedback to revise before revealing an example prompt."
    )

    with st.sidebar:
        st.subheader("Model settings")
        provider_name = ProviderName(
            st.selectbox("Model provider", [provider.value for provider in ProviderName])
        )
        defaults = PROVIDER_DEFAULTS[provider_name]
        model = st.text_input(
            "Model ID",
            value=defaults.model,
            key=f"model_{provider_name.name.lower()}",
            help="Use a model ID available to your provider account.",
        )
        key_widget = f"api_key_{provider_name.name.lower()}"
        api_key = st.text_input(
            defaults.key_label,
            type="password",
            key=key_widget,
        )
        st.button(
            "Clear this provider key",
            disabled=not bool(api_key),
            on_click=st.session_state.pop,
            args=(key_widget, None),
        )

        cloud_consent = st.checkbox(
            f"Send exercises, prompts, selected sources, and outputs to {provider_name.value}",
            key=f"consent_{provider_name.name.lower()}",
        )

        st.caption(
            f"Prompts and generated feedback are sent to {provider_name.value}. "
            "The key remains in this Streamlit session and is not written to disk."
        )

    state = st.session_state
    selection = (provider_name.name, model.strip())

    reset = st.button("Reset exercise")
    stored_task = state.get("sparkprompt_task")
    if (
        state.get("sparkprompt_provider_selection") != selection
        or reset
        or (stored_task is not None and not hasattr(stored_task, "source_budget"))
    ):
        for key in (
            "sparkprompt_task",
            "sparkprompt_turns",
            "sparkprompt_reference",
            "sparkprompt_live_sources",
        ):
            state.pop(key, None)
        state.sparkprompt_provider_selection = selection

    if api_key and cloud_consent:
        try:
            provider = create_provider(provider_name, api_key, model)
        except Exception:
            st.error("Check the key, model, connection, and quota.")
            return
    else:
        st.info(
            "Open **Worked Example** in the sidebar to see how SparkPrompt works, or add an "
            "API key and confirm transmission under **Model settings** to start a live exercise."
        )
        return

    if not state.get("sparkprompt_task"):
        with st.form("exercise_settings"):
            domain = st.text_input(
                "Domain",
                placeholder="e.g. Software engineering, customer support, data analysis",
                max_chars=200,
            )
            skills = st.text_input(
                "Skills to practice",
                placeholder="e.g. Write clear instructions, choose reliable sources",
                max_chars=1_000,
            )
            if st.form_submit_button("Generate exercise"):
                if not domain.strip():
                    st.warning("Enter a domain to practice in.")
                    return
                if not skills.strip():
                    st.warning("Enter at least one skill to practice.")
                    return
                try:
                    with st.spinner("Generating your exercise..."):
                        state.sparkprompt_task = generate_live_exercise(
                            provider, domain, skills.strip()
                        )
                except Exception:
                    st.error(
                        "Could not generate an exercise. "
                        "Check the key, model, connection, and quota."
                    )
                    return
                st.rerun()
        return

    render_live_chat(state.sparkprompt_task, provider)
