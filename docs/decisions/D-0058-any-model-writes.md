# D-0058: Any model can write in the studio, through one of four doors, and the verifier judges them all alike

- Status: accepted
- Date: 24 December 2026
- Decided by: Yahia, who asked for it: whoever uses the project can use any other model; Claude chose the design, with his permission to choose
- Recorded: 24 December 2026, with the code

## Context

The studio's poet was one model, Claude Opus 5.6 (D-0052), and its trials are what the project knows: 265 of its 265 poems pass whole
(D-0055). A stranger who finds the project may hold a key of another company, or none, or a model on his own computer. Nothing in the
verifier depends on who wrote a bayt. It reads the marks as they are written (D-0027) and says what it finds.

The services do not speak alike. On 24 December 2026, as their documentation and their users say:

- **Claude** is asked through Anthropic's own package, as in every trial.
- **OpenAI's chat completions** are also what OpenRouter, LM Studio, vLLM, llama.cpp and many others take, each with fields of its own that it
  refuses: one wants `max_completion_tokens` and another `max_tokens`, some take no JSON schema, some no system message, and models differ in
  how much they may write.
- **Google** has a form like OpenAI's, but since AI Studio began to give out keys that start with `AQ.` several projects report that it
  refuses them, while Google's own form takes them.
- **Ollama** has one too, but it cannot ask for a longer context, and by default a computer without a large graphics card gets 4,096 tokens,
  too few for five poems and the request.

## Options

1. A library that speaks to every service (LiteLLM).
2. OpenAI's form for everything, through its package.
3. Four small doors of our own, one for each form, that need nothing but Python except where Claude's own package is used.

## Decision

Option 3.

- **Naming a model.** `--model` takes a name that `configs/external/models.yaml` knows, a service and its own name for the model
  (`openrouter/...`, `ollama/qwen3:4b`), or the address of any server that speaks OpenAI's form (`http://localhost:8000/v1#name`). Given
  several times, the page offers a choice. `--models` lists what is known and what this computer has. Without it the studio starts as before,
  with Claude Opus 5.6. `--writer` is gone: Fanar is `--model fanar`.
- **Asking** (`arabic_poetry.generation.poet`): the system text, the request and the schema are the tested ones for every model, and the request
  to Claude is word for word what it was.
- **The doors** (`generation/doors.py`): Anthropic's package, OpenAI's form, Google's and Ollama's. When a service refuses a field, the door
  says the same without it, or another way, and remembers: a refused request costs nothing. What it cannot bend, such as a wrong key, an empty
  account or an unknown name, is told to the person in the page's own words, never in the service's, which can quote the request.
- **Keys** (`studio/keys.py`): one for each service, asked for once, hidden, and kept in the computer's keychain only if the person says so. A
  key that begins like another service's is refused before anything is sent. No key follows a redirect or leaves the computer without
  encryption. A model on the computer needs none.
- **Money.** Where the price is written in the file, a session stops before $10. OpenRouter says what each answer cost, and that is counted.
  Where nobody has written the price, the page shows the tokens and the session stops after 30 requests.
- **Weighing** is the same for all: the model's marks bind, and a word without marks is not guessed for it. The page says of every model but
  Claude Opus 5.6 that the project has not tried it, and that the verdict under each bayt is the evidence.

## Why

- The part worth having is the verifier, and it is the same for every poet.
- A person can now see the whole of it for nothing, with a model on their own computer.
- The doors are one file with no dependency, and its tests answer as each service does.

## Why not

- Option 1 brings a large package and its own dependencies to a studio that needs two, and hides which field was refused and why.
- Option 2 leaves Google's new keys and Ollama's short context unsolved, and would change how Claude is asked, which is what the trials tested.
- Asking a weaker model again with what the verifier found, until a bayt passes: it was not asked for, and it would be a second way to write
  with trials of its own. `tools/llm/try_model.py` is there to say first how a model does alone.

## What was tried and what was not

Of the models asked for five poems on a subject, only Claude Opus 5.6 has trials: 265 of its 265 poems pass whole. Qwen3 4B, small and free, was asked for real through Ollama: 0 of its 40 bayts keep the meter
(`docs/measurements/2026-12-24-any-model.md`). OpenAI's form was tried against Ollama's own server for it. OpenAI itself, Google and OpenRouter have not been met:
that takes a key, and this project holds none of theirs. Their doors are built from their documentation, and the prices are as their pages gave them on 24 December 2026.

## Revisit when

- Someone tries a service that is marked here as not met, and it refuses what the door says.
- A free model comes near the trials' counts. Then the studio could start with it for someone without a key.
- A weaker model's bayts fail often by one word: then asking again with the verifier's finding is worth a trial of its own.

## Amended 25 December 2026

- A person names a poet, such as `--model claude`, and its models come from its service's own list (D-0060). `configs/external/models.yaml` no longer holds the
  models that can be named, only the services and a few prices.
- The $10 is now one limit for the whole session. It was one for each model (P-0097).
