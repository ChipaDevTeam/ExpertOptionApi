# Optional Gemini explanations

The signal engine works offline. Gemini is optional and is not allowed to change a `CALL`, `PUT`, or `WAIT` result, submit orders, or create a confidence percentage.

The optional adapter uses Google's official GenAI Python SDK and Interactions API. Current SDK documentation uses `client.interactions.create(...)` and reads generated text through `output_text`. This adapter requests `store=false` and sends no screenshot. See [Google Gen AI Python SDK Interactions examples](https://googleapis.github.io/python-genai/) and [Google Gemini API reference](https://ai.google.dev/api/generate-content).

To enable the adapter, install the optional `google-genai` package and provide both `GEMINI_API_KEY` through a protected runtime secret store and `GEMINI_MODEL` set to a model enabled for the user's Google project. The adapter has no default model and fails before network use when either setting is missing. Never place either value in source code, a committed `.env` file, logs, or screenshots.

The adapter sends only structured signal fields. It does not send a screenshot, ExpertOption credentials, account/session data, or hidden chart content. The feature remains off unless the user configures a key and intentionally invokes an explanation. The repository tests do not make external Gemini calls.
