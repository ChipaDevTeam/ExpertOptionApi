# Optional Gemini explanations

The signal engine works offline. Gemini is optional and is not allowed to change a `CALL`, `PUT`, or `WAIT` result, submit orders, or create a confidence percentage.

The optional adapter uses Google's official GenAI Python SDK and Interactions API. The official Gemini API overview documents Python `google-genai` version **2.3.0 and later** for Interactions; a separate Google Cloud guide's `3.4.0` example concerns newer specialized workflows and is not required for this basic text interaction. The adapter uses `client.interactions.create(...)`, reads `output_text`, and requests `store=false`. See [Interactions API overview and SDK version support](https://ai.google.dev/gemini-api/docs/interactions-overview) and [Google Cloud Interactions developer guide](https://docs.cloud.google.com/gemini/platform/models/capabilities/interactions/developer-guide).

To enable the adapter, install the optional dependency with `pip install -e ".[gemini]"` (declared range `google-genai>=2.3.0,<4`) and provide both `GEMINI_API_KEY` through a protected runtime secret store and `GEMINI_MODEL` set to a model enabled for the user's Google API project. The adapter has no default model and fails before network use when either setting is missing. Never place either value in source code, a committed `.env` file, logs, or screenshots.

The adapter sends only structured signal fields. It does not send a screenshot, ExpertOption credentials, account/session data, or hidden chart content. The feature remains off unless the user configures a key and intentionally invokes an explanation. The repository tests do not make external Gemini calls.
