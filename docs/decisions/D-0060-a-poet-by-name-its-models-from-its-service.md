# D-0060: A person names Claude, GPT or Gemini, and its service says which models it has today

- Status: accepted
- Date: 25 December 2026
- Decided by: Yahia, at 10:36: versions change, are withdrawn by their companies, and a person may want an older one, so the project should not name them; Claude chose the design
- Recorded: 25 December 2026, with the code

## Context

D-0058 let any model write, and named them by version: twelve in `configs/external/models.yaml`, three of them in the README and in the tour at its top. A name
like that is true for some months. Then the company brings out the next one, which the file does not know, or withdraws this one, and a README that says
to type it is wrong. An older model could be asked for only by someone who knew how to write its name.

Every service can say itself what it has (read on 25 December 2026):

- **Anthropic**, through its package (2.25.0, `client.models.list()`): the newest first, each with its name in words, and marked when it is on its way
  out. Withdrawn ones are not on it.
- **[OpenAI](https://developers.openai.com/api/reference/resources/models/methods/list)**: names, the day each was made and, where it is known, the day it ends.
  Models that only draw, speak or listen are on the same list, and so are
  [some whose last day has passed](https://community.openai.com/t/model-shutdown-dates-have-been-added-to-the-api-models-endpoint/1412409).
- **[Google](https://ai.google.dev/api/models)**: names in words and what each can do, in pages, without a day.
- **[OpenRouter](https://openrouter.ai/docs/guides/overview/models)**: hundreds, those that write text unless asked for others, each with its price, its day and,
  where it is known, its last day.
- **Ollama** and servers that speak OpenAI's form: what is on the computer.

## Options

1. Keep the versions in the file, and change them when they change.
2. Name the company only, and let the studio always take its newest model.
3. Name the company, take the list from its service when the studio starts, and let the person pick on the page.
4. Take the list from a third party that follows every company, such as LiteLLM's.

## Decision

Option 3.

- **A poet has the name people know**: `--model claude`, `gpt`, `gemini`, `openrouter`, `ollama`, `lmstudio`, or a server's address. Without `--model` it is
  Claude, as before.
- **Its models come from its service**, asked with the person's own key when the studio starts, and stand in a list on the page, the newest first. What does
  not write text is left out, and so is what has ended. A last day that the service gives is shown beside the name.
- **What the page begins with**: for Claude the model the project was measured with; for GPT and Gemini one of middling price that the file names. When it is no
  longer on the list, the newest is. OpenRouter carries everybody's, so there the person picks first.
- **One model alone**, new or old, goes by its service's own name for it, known to this project or not, and is asked for even when the list does not have it.
  The start says so.
- **Older models** may write less at a time, or take no schema or no setting for thinking: what a Claude model refuses is now left out too, as it was for
  the others.
- **Without the list** the page offers the names that the price table has, and says that some may be gone.
- **Exact names stay where they are evidence.** 265 of 265 poems is a count of Claude Opus 5.6 and of no other, so every measurement, the demo and the public page
  go on naming it. A trial (`tools/llm/try_model.py`) takes one exact model. Prices carry the day they were read, and the page shows it.

A key that its service refuses is now found at the start, by the request for the list, and no longer by the first poem.

## Why

- Nothing in the project has to change when a company changes its models. What can go out of date is a help and no more: which model the page begins with, and
  the prices.
- A person sees what their own key can use, new and old, and needs to know no name by heart.

## Why not

- Option 1 is what went wrong here. It asks somebody to look after a list that others already keep.
- Option 2 takes the choice away, spends a person's money on a model they did not pick, and changes who writes from one day to the next without a word.
- Option 4 is one more party to trust and to reach, for what each service says itself.

## What was tried and what was not

Ollama's own list and the one it gives in OpenAI's form were read for real on 25 December, and a model picked from it on the page was asked: it answered in 76
seconds, and its five poems were weighed (none keeps the meter, and it is the smallest model there is on that computer). The lists of Anthropic, OpenAI,
Google and OpenRouter take a key, which this project does not hold: they are read as their documentation shows them, and the tests answer in that form.

`tests/test_model_counts.py` refuses a version, other than the measured one, in the README, the runbook, the figure, the public page and the studio.

## Revisit when

- Someone starts the studio with one of those keys and its list is not what is described here.
- A service's list grows so long that a person cannot find a model in it.
