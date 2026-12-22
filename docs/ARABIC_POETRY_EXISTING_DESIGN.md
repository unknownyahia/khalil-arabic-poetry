# Existing NLP project design

**As-built description · 21 December 2026**

The workspace contains two Jupyter notebooks and five vowel-marked Arabic poetry files attributed to Ahmed Shawqi. The main notebook demonstrates free text completion and sequential experiments with a shared English GPT-2 model. The second demonstrates pretrained text and image classification. The notebooks are the executable interface, and the saved cell outputs are the execution evidence. The corpus contains 1,414 line training records under the legacy code and 707 adjacent line pairs that could be candidate classical verses after source verification.

This document describes the supplied files and the behavior their code expresses. The matching design for planned work is in the [improved system design](ARABIC_POETRY_IMPROVED_DESIGN.md).

## 1. Workspace and runtime boundary

| Artifact | Role | Evidence in the snapshot |
| --- | --- | --- |
| [NLP_GPT2_Text_Generation.ipynb](../NLP_GPT2_Text_Generation.ipynb) | GPT-2 text generation, Reddit training example and two Arabic training examples | 30 cells, 20 containing Python. Executed code cells 2, 3, 5, 6 and 8 are recorded. |
| [NLP_PretrainedAndFinetune.ipynb](../NLP_PretrainedAndFinetune.ipynb) | BERT on IMDb and ResNet inference | 10 cells, six containing Python. Executed code cells 2 and 5 are recorded. |
| [Poetry/AhmedShawqi](../Poetry/AhmedShawqi/) | Five locally supplied text transcriptions | Strict UTF-8, CRLF line separators, one attributed poet and no embedded structured labels. |
| [Research improvement plan](../ARABIC_POETRY_RESEARCH_IMPROVEMENT_PLAN.md) | Research specification and source audit | Its appendix records SHA-256 values for both notebooks and all five text files. |

The main notebook requests a GPU in its Colab metadata and records T4 as the requested GPU type. Both notebooks record Python 3.12.9 in their language metadata and set `KERAS_BACKEND=jax` before importing Keras. The main notebook uses Keras mixed float16, feeds TensorFlow datasets into the Keras training API, and references TensorFlow Datasets, Colab Drive and KaggleHub. The second imports TensorFlow Datasets, NumPy and Matplotlib. Restarting the kernel clears the model objects, data variables, build caches and process-level overrides. The notebook metadata supplies environment hints, while actual library versions, accelerator used and resolved artifact revisions are absent from the saved run records.

| External input | Consumer and expected access |
| --- | --- |
| KerasHub `gpt2_base_en` | Main notebook cells 2–3 load the preset and tokenizer/preprocessor through the preset cache or downloader. |
| TensorFlow Datasets `reddit_tifu` | Main notebook cell 8 requests the training split. The saved log identifies `short/1.1.2`. |
| Colab Drive and the local Shawqi directory | Main notebook cells 13–15 mount Drive and read `Poetry/AhmedShawqi` relative to the configured working directory. |
| Kaggle dataset `haithemhermessi/sanad-dataset` | Main notebook cell 20 resolves a download or cache path at execution time. |
| KerasHub `bert_base_en_uncased` and TFDS `imdb_reviews` | Introductory notebook cell 5 loads the classifier and both IMDb splits. |
| KerasHub `resnet_50_imagenet` and a Wikimedia image | Introductory notebook cell 9 loads the image classifier and downloads a California quail image through Keras utilities. |

The notebooks and text files contain the supplied execution code and data. A live run also creates library caches and kernel state. Fitted weights and optimizer state live in that kernel, and the notebooks capture whatever outputs were saved with their cells.

The original notebooks include Colab execution metadata with a display name and user identifier. Archive the originals privately by their audited digests. A publishable derivative receives a separate digest after removing personal execution metadata and reviewing any saved output included in that copy.

## 2. GPT-2 notebook

### Entry point and data flow

```mermaid
flowchart LR
    P["English GPT-2 preset"] --> M["Shared GPT-2 model in the kernel"]
    U["English and Arabic prefixes"] --> M
    R["TFDS Reddit documents"] --> M
    S["Shawqi physical text lines"] --> M
    F["SANAD first directory"] --> M
    A["SANAD all listed directories"] --> M
    M --> O["Notebook text, timing and training output"]
```

The diagram shows the dependencies. In cell order the notebook generates from the pretrained model, offers a Reddit adaptation, reuses the model for Shawqi, then reuses it for the two SANAD sections. The data iterators and optimizer are rebound across training sections. Running individual cells in a different order can therefore change which weights, optimizer, data and sampler are active. There is one preset load site for the GPT-2 object.

| Cells, one-based | Operation and inputs | Output or state transition |
| --- | --- | --- |
| 1–3 | Describe the workflow, choose JAX and mixed float16, create a length-256 GPT-2 preprocessor and load the English preset with it. | `preprocessor` and `gpt2_lm` become shared kernel objects. |
| 4–6 | Generate for two English prefixes at `max_length=100` and two Arabic prefixes at `max_length=200`. | Printed completions for all four prompts. The English pair also prints timings. |
| 7–9 | Load Reddit supervised tuples, inspect the first pair, discard the title, batch documents, then take up to 1,000 batches and fit for one epoch. | Saved download and cardinality output in cell 8. Cell 9 would update `gpt2_lm`. |
| 10–11 | Generate with the basketball prefix under the active sampler and demonstrate explicit top-k and greedy sampling. | Would print completions and time the first call. The last explicit sampler in cell 11 is greedy. |
| 12–15 | Introduce Arabic poetry, mount Drive, switch working directory and load the local text files. | `data_collection` would become one list of physical lines. The loader would print filenames and samples. |
| 16–17 | Batch and fit the poetry lines for three epochs, then generate twice with one Arabic prefix and once with the other. | Would update the shared model, print generations and time the first one. |
| 18–21 | Move to the large Arabic dataset, resolve SANAD and list returned directories and counts. | Would produce a SANAD cache path and directory inventory. |
| 22–26 | Load the contents of the first returned SANAD directory, train for one epoch and prompt with ` سجل استثماري`. | The selected directory would supply the text samples. The model would continue from its current state. |
| 27–30 | Load all entries from all returned SANAD directories, train for one epoch and repeat the finance prompt. | Would further update the existing model and print a completion. |

### Model, inputs and output contract

The preset is an English, case-sensitive GPT-2 with 12 decoder layers and approximately 124.4 million parameters according to the Keras card. The notebook supplies a preprocessor with a configured sequence length of 256. The task accepts raw strings, tokenizes inside KerasHub, computes next-token logits with a causal decoder, and decodes sampled token continuations. In training the causal preprocessor supplies shifted next-token targets and padding weights. The notebook keeps the existing vocabulary when it moves from English data to Arabic. [Keras GPT-2 preset card](https://huggingface.co/keras/gpt2_base_en) · [Causal LM API](https://keras.io/keras_hub/api/models/gpt2/gpt2_causal_lm/) · [GPT-2 preprocessor API](https://keras.io/api/keras_hub/models/gpt2/gpt2_causal_lm_preprocessor/)

| Prompt in the pretrained example | `max_length` | Saved evidence |
| --- | ---: | --- |
| `My trip to Yosemite was` | 100 | English continuation and 35.25 s. |
| `That Italian restaurant is` | 100 | English continuation and 7.36 s. |
| `وَكُن في الطَريقِ` | 200 | Arabic-script continuation with frequent malformed words. |
| `وَما السَيفُ` | 200 | Arabic-script continuation with frequent malformed words. |

The generation calls use a token sequence ceiling, and stored output includes the input prefix. A user changes the desired content by editing the prefix, which acts as the only task input. The notebook prints the returned string directly for human inspection. The two timings describe two calls in one saved session. Benchmarking them would require the actual output lengths, device and compilation and cache state. [KerasHub generation documentation](https://keras.io/api/keras_hub/models/gpt2/gpt2_causal_lm/) · [KerasHub execution and compilation guide](https://keras.io/keras_hub/getting_started/)

### Training mechanics

All four adaptation sections compile the same model with sparse categorical cross-entropy on logits, Adam and weighted token accuracy. The code builds a polynomial decay starting at `5e-5` and ending at zero, with the decay span set to the dataset batch count multiplied by the epoch count. The compile call installs a new optimizer for that stage. The notebook continues from the model weights currently in memory. The sampler examples explicitly recompile the model, and the exact implicit settings at a later compile depend on the resolved KerasHub version.

| Stage | Text supplied to the preprocessor | Batching, duration and state |
| --- | --- | --- |
| Reddit | Each dataset item is a document/title pair. The map keeps the document after the first printed inspection. | Batch 32, then cache and prefetch. The saved counts are 2,492 batches and 79,740 items before `take(1000)`. One scheduled epoch over at most 32,000 documents. |
| Shawqi | Every physical text line collected with `all_char.split('\n')`. | Batch 16, cache and prefetch. The current files would yield 89 batches, including a last batch of six, and a 267-step decay span across three epochs. |
| SANAD initial subset | Text lines from the first entry of `os.listdir(path)`, first iterated as a directory. | Batch 16, cache and prefetch, one epoch. The earlier finance assignment is overwritten inside the loop. |
| SANAD complete | Text lines from every directory yielded by the same listing interface. | Batch 16, cache and prefetch, one epoch. This stage reloads the corpus and carries forward the existing model. |

Each training section fits on the iterator it builds, in iterator order, with the kernel's active random state. Its training call uses loss and weighted accuracy during the scheduled epochs. Re-executing a fit cell can update the in-memory weights again. The file traversal iterates the returned directory entries and opens each in text mode using the process default encoding. Python then translates CRLF to LF. On the supplied files, splitting yields one nonempty sample per line. Other file layouts can emit empty examples or stop iteration on an unreadable entry.

### Poetry corpus representation

The poems are stored as diacritized text, named by an excerpt or opening words. The underlying files use line boundaries as their only visible separator. The original reader passes each line into GPT-2 independently. The proposed pairing column describes an audit operation on the original files, separate from the training representation.

| Filename in display NFC | Bytes | Physical lines | Adjacent line pairs | Lines changed by NFC |
| --- | ---: | ---: | ---: | ---: |
| `Ahmed01 همت الفلك.txt` | 33,036 | 528 | 264 | 176 |
| `Ahmed02 بسيفك يعلو.txt` | 37,897 | 520 | 260 | 271 |
| `Ahmed03 كم في الفتح.txt` | 13,059 | 176 | 88 | 70 |
| `Ahmed 04 أنادي الرسم.txt` | 7,511 | 120 | 60 | 46 |
| `Ahmed 07 أعدت.txt` | 5,179 | 70 | 35 | 41 |
| **Total** | **96,682** | **1,414** | **707** | **604** |

Each file has one CRLF between adjacent lines and no terminal LF. One physical line has surrounding ASCII whitespace. The audit found zero exact line repeats as read, after NFC, and after removing combining marks from the NFC view. This comparison addresses exact line equality. An edition check is needed for verse boundaries, including where words or punctuation appear separated unusually. The notebook names AlDiwan as a source and the workspace supplies no per-record edition or license decisions. The two accented filenames above are displayed in NFC. A replay should use the actual filesystem paths and original byte digests.

### Working directory and dependencies across cells

Cell 13 imports Colab Drive and mounts it under `/content/drive`. It builds `/content/drive/My Drive/research/codePython/NLP` from a notebook constant, calls `os.chdir`, and sets the process timezone to `US/Eastern` before `time.tzset()`. Later relative paths depend on this global change. Cell 15 expects the poetry files beneath that directory. Cell 20 resolves a new SANAD cache path. The directory listing order determines the first subset's training input. The finance wording appears later as an inference prefix.

A sequence starting at cell 12 needs the model from cells 2–3 and the TensorFlow and Keras imports in scope. A complete sequential run could start poetry from Reddit-updated weights. An isolated run that executes setup and the poetry cells could start from pretrained weights. The recorded snapshot contains executions for pretrained inference and Reddit data loading. It leaves all weight updates and subsequent Arabic outputs unobserved.

## 3. Introductory pretrained-model notebook

```mermaid
flowchart LR
    B["English BERT preset"] --> C["Sentiment classifier"]
    I["IMDb train and test datasets"] --> C
    X["Two English review strings"] --> C
    C --> Y["Predictions printed on execution"]
    R["ResNet ImageNet preset"] --> Z["Image classifier"]
    Q["Downloaded quail image"] --> Z
    Z --> V["Predictions and image display on execution"]
```

| Cells, one-based | Behavior | Evidence |
| --- | --- | --- |
| 1–3 | Refer to KerasHub, set JAX and import libraries. | Cell 2 has an execution count. Cell 3 is empty Markdown. |
| 4–5 | Create `BertClassifier.from_preset("bert_base_en_uncased", activation="softmax", num_classes=2)` and load IMDb train and test with batch size 16. | Saved output `1563` for the number of training batches, consistent with 25,000 training examples. [IMDb dataset specification](https://www.tensorflow.org/datasets/catalog/imdb_reviews) |
| 6–7 | Fit with `imdb_test` passed as validation data, then print predictions for one positive and one negative English sentence. | Source cells specify the operations. The snapshot has no fitted weights, evaluation metrics or prediction output. |
| 8–10 | Replace `classifier` with the ImageNet ResNet preset, fetch an image through `keras.utils.get_file`, load it and call `predict(np.array([image]))`. Cell 9 calls `keras_hub.utils.decode_imagenet_predictions(preds)` and cell 10 displays the input with Matplotlib. | The source specifies decoded predictions and image display. Both cells are unexecuted in the supplied snapshot. |

The text task receives batches of strings and IMDb labels. It initializes a binary softmax head through KerasHub and delegates preprocessing and classification to the task object. The supplied IMDb test split serves as the validation set during fitting, making its use part of model development. The image task loads a single file into a pixel array with a batch dimension and uses a separate ImageNet model instance. Running the BERT prediction cell after the ResNet cell would address the image model bound to the same symbol. Fresh ordered execution gives each example its intended object.

## 4. Observable outputs and current boundaries

| Area | Supplied design | Consequence for interpretation |
| --- | --- | --- |
| User interaction | Edit cells, run them in a stateful kernel and inspect printed outcomes. | The execution order and external runtime are part of the interface. |
| Text generation | One string per generation call under the active model and sampler. | Human reading of the examples is the available quality evidence. |
| Arabic poetry data | Five one-poet files consumed as isolated lines. | The input is individual hemistich-like samples, with any poem structure and stylistic constraints implicit in the text. |
| Data and model versioning | Preset names, notebook JSON and local text files. | A historical replay can identify the files but must choose versions for previously unrecorded dependencies and weights. |
| Training evidence | Source operations and limited saved data-loading output. | Training effectiveness, adapted output quality and throughput remain unmeasured in the supplied snapshot. |
| Evaluation and release | Two preliminary English timings, a few generation outputs and an IMDb batch count. | Meter and rawī compliance, literary judgments, originality, service behavior and reproducible performance require the research workflow described in the improved design. |

The read-only audit validated the two notebook JSON structures with `nbformat`, parsed all 26 Python cells, checked the five text files as strict UTF-8 and compared all seven SHA-256 digests to the research plan. It confirms the saved source and output state. Model execution and external data loading belong to a future pinned replay.
