# Choosing who writes: any model in the studio

You name a poet when the studio starts, or several, and the page lists the models that its service has that day, new and old (D-0058, D-0060). The
verifier weighs whatever comes back. Start it from the repository root with Python 3.12 or newer. `python -m arabic_poetry.studio --models` prints whom you
can name and what is on this computer.

## Setting up

Every model but Claude's needs PyYAML and nothing else:

```
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\Activate.ps1
pip install PyYAML keyring         # keyring is optional: it lets the computer's own keychain keep a key
pip install -e . --no-deps
```

For Claude, `pip install -r tools/studio/requirements-claude.txt` in place of the third line. For Fanar-2-Diwan see [`fanar.md`](fanar.md).

## Naming a poet

| You have | Start the studio with |
| --- | --- |
| an [Anthropic key](https://platform.claude.com/settings/keys) | `--model claude`, which is also what it does without `--model` |
| an [OpenAI key](https://platform.openai.com/api-keys) | `--model gpt` |
| a [Gemini key](https://aistudio.google.com/apikey) | `--model gemini` |
| an [OpenRouter key](https://openrouter.ai/keys) | `--model openrouter`: hundreds of models by many companies, so the page waits for you to pick one |
| no key | [Ollama](https://ollama.com/download) with a model of your choice, `ollama pull <name>`, then `--model ollama`. LM Studio with its server on: `--model lmstudio` |
| a server of your own | `--model http://localhost:8000/v1`: its address. vLLM, llama.cpp and most others speak OpenAI's form |
| several of these | `--model` several times: `--model claude --model gpt --model ollama` |

**The list is the service's own.** The studio asks for it when it starts, so nothing here has to change when a company brings out a model or withdraws one.
Models that only draw, speak or listen are left out, and so are those whose last day has passed. Where a service says when a model will go, the page
shows it beside the name. If the list cannot be had, the page offers the names this project knew on the day its prices were read, and says so.
OpenAI's «pro», «codex» and other special models are left out of GPT's list too, since OpenAI takes them in another form than the one the studio speaks.
OpenRouter takes them in the common form: start with `--model openrouter` and pick them there.

**What the page begins with.** For Claude it is Claude Opus 5.6, the one the project was measured with; for GPT and Gemini a model of middling price that the
file names (`first` in `configs/external/models.yaml`). When it is no longer on the list, the newest takes its place.

**One model alone, new or old.** Give its service's own name for it, with the service in front where the name does not say whose it is:
`--model claude-opus-5-6`, `--model openai/<name>`, `--model google/<name>`, `--model openrouter/<name>`, `--model ollama/<name>`,
`--model "http://localhost:8000/v1#<name>"`. It is asked for by that name even when the list does not have it, and the start says so. An older model may
write less at a time, or take no schema or thinking time: what it refuses is left out, and the request is sent again.

## Keys and money

- The studio asks for a service's key in the terminal and shows nothing while you paste it. It offers to keep it in the computer's own keychain;
  `--forget-key` removes every key it kept. A key is never printed or logged, is never sent to the page, and goes to its own service alone: one
  that begins like another service's is refused.
- Where there is no terminal it reads the service's usual variable (`OPENAI_API_KEY`, `GEMINI_API_KEY` and so on). A server named by its address gets
  `STUDIO_API_KEY`, if it is set.
- The page shows what each answer cost, and the day the price was read, since prices change. They are in `configs/external/models.yaml`; OpenRouter says its own.
  A session stops before it can spend more than $10, all its models together (P-0097). Where nobody has said a model's price, the page says so before you ask
  and shows its tokens after, and the session stops after 30 such requests: look the price up first, since some models cost a hundred times what others do.
  A model on your own computer costs nothing.

## What to expect

Of the models asked this way, only Claude Opus 5.6 has trials: 265 of its 265 poems pass whole (D-0055). Qwen3 4B, small enough for most laptops, is far from
that: 0 of its 40 bayts keep the meter (`docs/measurements/2026-12-24-any-model.md`). No model of OpenAI's, Google's or OpenRouter's has been asked for a poem
from here, since that takes a key: only OpenRouter's list, and how the three refuse a wrong key, were met for real (D-0060). Their doors are written from
their documentation and tested against a stand-in, and the page says of every model but Claude Opus 5.6 that it has not been tried. What was found is
true of the model it was found for, and of no newer one.

To see how a model does before you trust it, let the verifier count:

```
python tools/llm/try_model.py ollama/qwen3:4b                   # four meters, five poems of two bayts in each
python tools/llm/try_model.py openai/<name> --requests 23 --out mine.json
```

A model on a computer without a large graphics card is slow: five short poems took 7 to 11 minutes from Qwen3 4B on two processor cores.

## When it does not work

| The page says | What it means |
| --- | --- |
| رفضت خدمة … المفتاح | The service refused the key: revoked, copied in part, or not allowed this model |
| ليس عند … نموذجٌ باسم … | No such model there for this key: withdrawn, or not in your plan. Pick another. For Ollama, `ollama pull` it first |
| لا يجيب … على هذا الجهاز | Ollama or LM Studio is not running, or its server is off |
| يُسأل … عند … بصيغةٍ أخرى | The service takes this model in another form than the studio's: pick another, or ask for it through OpenRouter |
| لا تكفي ذاكرة هذا الجهاز لتشغيل … | The model is too large for this computer: try a smaller one |
| بلغت هذه الجلسة حدّها | $10, or 30 requests to models without a price. Start the studio again to go on |
| لم يأتِ جواب … على صورة قصائد | The model did not answer in the form it was asked for, twice |

If a service refuses a request that this page says should work, `src/arabic_poetry/generation/doors.py` is the file to look at, and
`tests/studio/test_any_model.py` shows how each service answered when it was written.
