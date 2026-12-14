# Chatbot architecture

```text
app.py
  Page configuration, model warm-up and application entry point

ui/
  application.py                 Page-level composition and ordered rendering
  sidebar.py                     Domain selection, consent, index refresh and user guide
  chat_panel.py                  Suggestions, chat history, input handling and feedback
  components.py                  Header, technical details, domain card and license footer
  session.py                     Anonymous session ID and per-domain chat lifecycle
  constants.py                   Welcome messages and suggested questions
  usage.py                       Best-effort consented logging and failure notices

services/
  domain_registry.py             CSV domain settings and routing rules
  chat_service.py                UI-independent question-to-answer flow
  input_safety_service.py        Reject injection-like and malformed input
  intent_service.py              Route the selected FAQ domain and intent
  retrieval_service.py           Filter by domain + intent; rank FAQ matches
  llm_service.py                 Local/remote Ollama adapter for general chat
  link_service.py                Official and query-specific fallback links
  maintenance_service.py         Rebuild the FAQ index and run its validation
  config.py                      Data namespaces and local file paths
  data_service.py                CSV validation, canonical-answer checks, SQLite index
  synthetic_service.py           Generate fact-preserving FAQ question variants
  text_utils.py                  Unicode normalization and character n-grams
  usage_log_service.py           Consent-based metadata and feedback events
  validation_service.py          Holdout, stratified K-fold and safety checks

train.py
  CLI that calls the same maintenance service used by the Streamlit sidebar

generate_synthetic.py
  CLI for generating the synthetic question file only

model.py
  Compatibility imports for older callers; it does not contain or train an LLM

tests/
  test_chat_service.py           Conversation routing, safety and booking limits
  test_intent_service.py         Natural phrasing to FAQ intent routing
  test_llm_service.py            Cache and endpoint safety
  test_retrieval_service.py      Namespace-isolated retrieval
  test_usage_log_service.py      Privacy-safe logging and storage failure handling
```

The dependency direction is one way: `app.py` starts `ui.application`; UI modules call services; service modules call data, intent, retrieval, logging and model adapters. Services never depend on UI modules. Chat history and input widgets are kept separate per FAQ domain. Index generation and validation share `maintenance_service.py` so the CLI and sidebar use the same workflow. The older `model.py` module only re-exports service functions for compatibility; new code imports directly from `services/`.

## Answer flow

1. Inspect the input and block known instruction-override patterns or malformed text.
2. Use the user's selected namespace and classify the FAQ intent.
3. Query only SQLite rows matching both namespace and intent.
4. Return the canonical answer only after the selected domain and FAQ intent have been validated and the match score passes the configured minimum. Otherwise, withhold the answer. Match scores and example questions stay out of the chat UI.
5. Send only general non-FAQ conversation to Qwen 3.5 4B through Ollama.

## Data isolation

The selected UI namespace becomes a parameterized SQLite filter. Intent is required before retrieval. Synthetic questions use source-train intents and canonical answers; variants that duplicate or closely resemble a source test question are excluded. Synthetic records are included only when their intent and answer match the canonical answer from that namespace's source CSV. Topic markers in the domain registry keep registered FAQ topics out of the general LLM path. Additional domains are added through the registry with keyword or entity-and-action routing rules.

## Adding a domain

Add a CSV and one `DomainConfig` entry with its source filename, topic markers, suggestions, routing cues, and any verified official URL. Keyword routing is suitable when a question cue maps directly to an intent. Entity-and-action routing is suitable when a destination or item and an action must both be present. The synthetic question generator uses curated paraphrases for the current school and rail datasets and source-question variations for other registered datasets. Add routing and namespace-isolation tests, then run the holdout, safety, and stratified K-fold validation before using the new source.

## Caching and feedback

The FAQ document TF-IDF matrices are cached by the immutable tuple of indexed questions. General LLM answers use a 128-entry in-process LRU cache keyed by a hash of normalized text, short sanitized conversation history, and model name. Cache entries are not written to disk.

Optional thumbs feedback is a review signal only. The project does not perform online reinforcement learning. Feedback is stored only after opt-in, without the question or answer text, and must be reviewed before changing the CSV or model instructions.
