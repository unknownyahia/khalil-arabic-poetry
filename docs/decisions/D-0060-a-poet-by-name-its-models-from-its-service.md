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
  [some whose last day has passed](https://community.openai.com/t/model-shutdown-dates-have-been-added-to-the-api-models-endpoint/1412409), and some that are asked
  in another form alone, such as [its pro models](https://developers.openai.com/api/docs/models/gpt-5.5-pro.md).
- **[Google](https://ai.google.dev/api/models)**: names in words and what each can do, in pages, without a day.
- **[OpenRouter](https://openrouter.ai/docs/guides/overview/models)**: hundreds, open to everyone without a key, each with its price, its day, the ways it can be asked
  and, where it is known, its last day. Near a fifth of them are [batch models](https://openrouter.ai/docs/guides/features/batch-api), which answer within a day and
  not now.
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
  not write text is left out, and so is what has ended or cannot be asked now, in the form that the studio speaks (P-0098). A last day that the service
  gives is shown beside the name.
- **What the page begins with**: for Claude the model the project was measured with; for GPT and Gemini one of middling price that the file names. When it is no
  longer on the list, the newest is. OpenRouter carries everybody's, so there the person picks first.
- **One model alone**, new or old, goes by its service's own name for it, known to this project or not, and is asked for even when the list does not have it.
  The start says so.
- **Older models** may write less at a time, or take no schema or no setting for thinking: what a Claude model refuses is now left out too, as it was for
  the others.
- **Without the list** the page offers the names that the price table has, and says that some may be gone.
- **Exact names stay where they are evidence.** 265 of 265 poems is a count of Claude Opus 5.6 and of no other, so every measurement, the demo and the public page
  go on naming it. A trial (`tools/llm/try_model.py`) takes one exact model. Prices carry the day they were read, and the page shows it.

- **A price that is not known is said before the model is asked**, beside its name, and no longer only after its answer: a model without a price here is now one
  click away, and some cost a hundred times what others do.

A key that its service refuses is now found at the start, by the request for the list, and no longer by the first poem. OpenRouter shows its list whatever
the key, so there another page is asked first, which opens to a right key alone.

## Why

- Nothing in the project has to change when a company changes its models. What can go out of date is a help and no more: which model the page begins with, the
  prices, and the words by which OpenAI's and Google's names for models that draw, speak or listen are told from those that write.
- A person sees what their own key can use, new and old, and needs to know no name by heart.

## Why not

- Option 1 is what went wrong here. It asks somebody to look after a list that others already keep.
- Option 2 takes the choice away, spends a person's money on a model they did not pick, and changes who writes from one day to the next without a word.
- Option 4 is one more party to trust and to reach, for what each service says itself.

## What was tried and what was not

For real, on 25 December 2026:

- Ollama's own list, and the one it gives in OpenAI's form. A model picked from it on the page was asked: it answered in 76 seconds, and its five poems were
  weighed (none keeps the meter, and it is the smallest model on that computer).
- OpenRouter's whole list, which found what the stand-ins had not (P-0098): 489 models, of which the page offers 372, by 59 makers.
- How each of the four refuses a key that was made up: the studio says so at the start.
- The names on the companies' own pages of their models, told apart into those that write and those that do not.

The lists of Anthropic, OpenAI and Google take a key, which this project does not hold. They are read as their documentation shows them, and the tests answer in
that form. None of the four has been asked for a poem since D-0058 gave the studio its doors: the request to Claude is held to the one that the trials tested, word
for word (`tests/studio/test_claude_studio.py`), and the other three have never been asked from here.

`tests/test_model_counts.py` refuses a version, other than the measured one, in the README, the runbook, the figure, the public page and the studio.

## Revisit when

- Someone starts the studio with one of those keys and its list is not what is described here.
- OpenAI brings out a model for everyday work that is not asked in the common form (chat completions). Then its own door is to speak OpenAI's newer one, as its pro
  models already need.
- A service's list grows so long that a person cannot find a model in it.
