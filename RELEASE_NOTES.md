# SparkPrompt 0.1.0 release notes

SparkPrompt teaches prompt writing and context selection together. Generate an exercise, choose sources within its budget, and see the model answer and feedback. Revise before revealing an example prompt and recommended sources. Worked Example is available without an API key.

## Scope and data handling

- Relevance, Clarity, and Completeness scores are formative feedback. They depend on the model and exercise and do not certify prompt quality.
- Live mode requires a supported provider account, an API key, and consent. The provider receives exercise inputs, prompts, source selections, and model outputs as needed for generation and coaching. Provider retention depends on the account and provider terms. OpenAI response storage is disabled in the adapter.
- The hosted demo runs on Streamlit Community Cloud. Provider availability, model access, quotas, and latency can vary. The provider key is kept in the active app session. Use synthetic exercises and keep confidential material and credentials out of prompts.
- The wheel contains Python modules. Run the Streamlit UI from the matching source snapshot.

## Acceptance record

- OpenAI passed live workflow tests during development. The latest hosted failure path showed a generic, readable error without displaying the key. Gemini and Anthropic live acceptance remain open because credentials were unavailable.
- One live agent exercised all 14 skill scenarios. Eleven passed as written. The attachment, comparison, and domain-task cases passed after supplying missing inputs. This does not verify automatic skill discovery across agent hosts.
- Windows Chrome, hosted app: forward and reverse keyboard focus worked across Domain, Skills to practice, and Generate exercise. The browser accessibility tree exposed the field labels, provider controls, navigation, and Worked Example disclosures. The Worked Example was readable at 390 CSS pixels with the sidebar collapsed. With the sidebar open, the Home view showed clipping during the narrow-viewport check. Screen-reader announcements, measured contrast, and a confirmed 200 percent zoom pass remain open.

## First-release recovery drill

Built the candidate wheel from 8409ebf and rebuilt a fallback wheel from 59f06dd. Installed the candidate in an isolated Python 3.11 environment, then reinstalled the fallback and verified the earlier prompt-template version imported and the newer live-exercise module was absent. Both snapshots had the same SHA-256 lockfile hash, so there was no dependency-version change to reverse. This was a wheel reinstall and import check with dependencies excluded, not a hosted rollback or a full clean dependency reinstall. No earlier published wheel exists.
