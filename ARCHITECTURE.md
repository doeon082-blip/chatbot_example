# Chatbot architecture

```text
app.py
  Streamlit layout, chat history, opt-in logging and answer feedback
ui/
  components.py                  Streamlit-native header, suggestions, detail panel and chat message

services/
  chat_service.py                UI-independent question-to-answer flow
  input_safety_service.py        Reject injection-like and malformed input
  intent_service.py              Route the selected FAQ domain and intent
  retrieval_service.py           Filter by domain + intent; rank FAQ matches
  llm_service.py                 Local/remote Ollama adapter for general chat
  link_service.py                Official and query-specific fallback links

  config.py                      Data namespaces and local file paths
  data_service.py                CSV validation, canonical-answer checks, SQLite index
  synthetic_service.py           Generate fact-preserving FAQ question variants
  text_utils.py                  Unicode normalization and character n-grams
  usage_log_service.py           Consent-based metadata and feedback events
  validation_service.py          Holdout, stratified K-fold and safety checks

tests/
  test_chat_service.py           Routing, safety, cache, booking, logs, data isolation
```

## Answer flow

1. Inspect the input and block known instruction-override patterns or malformed text.
2. Use the user's selected namespace and classify the FAQ intent.
3. Query only SQLite rows matching both namespace and intent.
4. Return the canonical answer only after the selected domain and FAQ intent have been validated. Match scores and example questions stay out of the chat UI.
5. Send only general non-FAQ conversation to Qwen 3.5 4B through Ollama.

## Data isolation

The selected UI namespace becomes a parameterized SQLite filter. Intent is required before retrieval. Synthetic records are included only when their intent and answer match the canonical answer from that namespace's source CSV. A query containing unsupported school or rail topics is held back from the general LLM path.

## Caching and feedback

The FAQ document TF-IDF matrices are cached by the immutable tuple of indexed questions. General LLM answers use a 128-entry in-process LRU cache keyed by a hash of normalized text, short sanitized conversation history, and model name. Cache entries are not written to disk.

Optional thumbs feedback is a review signal only. The project does not perform online reinforcement learning. Feedback is stored only after opt-in, without the question or answer text, and must be reviewed before changing the CSV or model instructions.
