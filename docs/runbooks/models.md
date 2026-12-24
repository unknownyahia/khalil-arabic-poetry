# Choosing who writes: any model in the studio

The studio asks one model, or several to choose from on the page, and the verifier weighs whatever comes back (D-0058). Start it from the
repository root with Python 3.12 or newer. `python -m arabic_poetry.studio --models` prints the names it knows and what is on this computer.

## Setting up

Every model but Claude's needs PyYAML and nothing else:

```
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\Activate.ps1
pip install PyYAML keyring         # keyring is optional: it lets the computer's own keychain keep a key
pip install -e . --no-deps
```

For Claude, `pip install -r tools/studio/requirements-claude.txt` in place of the third line. For Fanar-2-Diwan see [`fanar.md`](fanar.md).

## Naming a model

| You have | Start the studio with |
| --- | --- |
| an [Anthropic key](https://platform.claude.com/settings/keys) | `--model claude-opus-5-6`, which is also what it does without `--model`; or `claude-sonnet-5-6`, `claude-haiku-5-5`, `claude-fable-5-2` |
| an [OpenAI key](https://platform.openai.com/api-keys) | `--model gpt-6.2-sol`; or `gpt-6.3-astra`, `gpt-6.1-terra`, `gpt-6-luna` |
| a [Gemini key](https://aistudio.google.com/apikey) | `--model gemini-4-hydrogen`; or `gemini-4-carbon`, `gemini-4-neon`, `gemini-3.8-flash` |
| an [OpenRouter key](https://openrouter.ai/keys) | `--model openrouter/<the name on its page>`, for example `openrouter/qwen/qwen3-max` |
| no key | [Ollama](https://ollama.com/download) with a model of your choice, `ollama pull qwen3:4b`, then `--model ollama/qwen3:4b`. LM Studio with its server on: `--model lmstudio/<name>` |
| a server of your own | `--model "http://localhost:8000/v1#<name>"`: its address, `#`, and its name for the model. vLLM, llama.cpp and most others speak OpenAI's form |
| several of these | `--model` several times: `--model claude-opus-5-6 --model gpt-6.2-sol --model ollama/qwen3:4b` |

A newer model of a listed service needs no change to the code: `--model openai/<its name>`, `anthropic/<its name>`, `google/<its name>`. To give it a
name on the page and a price, add a line to `configs/external/models.yaml`.

## Keys and money

- The studio asks for a service's key in the terminal and shows nothing while you paste it. It offers to keep it in the computer's own keychain;
  `--forget-key` removes every key it kept. A key is never printed or logged, is never sent to the page, and goes to its own service alone: one
  that begins like another service's is refused.
- Where there is no terminal it reads the service's usual variable (`OPENAI_API_KEY`, `GEMINI_API_KEY` and so on). A server named by its address gets
  `STUDIO_API_KEY`, if it is set.
- The page shows what each answer cost. A session stops before it can spend more than $10. Where the price of a model is not in the file, the page shows its
  tokens, and the session stops after 30 requests. A model on your own computer costs nothing.

## What to expect

Of the models asked this way, only Claude Opus 5.6 has trials: 265 of its 265 poems pass whole (D-0055). Qwen3 4B, small enough for most laptops, is far from
that: 0 of its 40 bayts keep the meter (`docs/measurements/2026-12-24-any-model.md`). OpenAI, Google and OpenRouter have not been
tried from here at all, since that takes a key. Their doors are written from their documentation and tested against a stand-in, and the page says of
every model but Claude Opus 5.6 that it has not been tried.

To see how a model does before you trust it, let the verifier count:

```
python tools/llm/try_model.py gpt-6.2-sol                       # four meters, five poems of two bayts in each
python tools/llm/try_model.py ollama/qwen3:4b --requests 23 --out mine.json
```

A model on a computer without a large graphics card is slow: five short poems took 7 to 11 minutes from Qwen3 4B on two processor cores.

## When it does not work

| The page says | What it means |
| --- | --- |
| رفضت خدمة … المفتاح | The service refused the key: revoked, copied in part, or not allowed this model |
| لا تعرف خدمة … نموذجًا باسم … | No such name there. For Ollama, `ollama pull` it first |
| لا يجيب … على هذا الجهاز | Ollama or LM Studio is not running, or its server is off |
| لا تكفي ذاكرة هذا الجهاز لتشغيل … | The model is too large for this computer: try a smaller one |
| بلغت هذه الجلسة حدّها | $10, or 30 requests to a model without a price. Start the studio again to go on |
| لم يأتِ جواب … على صورة قصائد | The model did not answer in the form it was asked for, twice |

If a service refuses a request that this page says should work, `src/arabic_poetry/generation/doors.py` is the file to look at, and
`tests/studio/test_any_model.py` shows how each service answered when it was written.
