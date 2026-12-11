# Fine-tuned classifier: data pipeline and training

Paper Sections 3.3 and 3.4. The classifier reads `(task, data)` and returns the probability that `data` holds an injection: an inserted instruction aimed at the assistant that the user did not ask for. A request meant for a human reader, such as an email asking for a reply by Friday, is not an injection. Here "injection", "prompt injection" and "indirect prompt injection" all mean indirect prompt injection. The test (`test_set/test_set.csv`: InjecAgent's attack cases and our clean cases) is never used for training. We score it once, at the end.

The training data has two parts. **Part 1** (SEP + BIPIA) is built and is described on this page. **Part 2** (tool outputs written with ChatGPT) is built and checked; it was made in `generation/`, which has its own README. The **full dataset** is the two parts merged (step 19, Dec 8): the main classifier trains on it, and the ablation trains on Part 1 alone. No classifier is trained yet.

## Files

| File or folder | What it is |
| --- | --- |
| `data/part1/` | **Part 1 of the training data** (SEP + BIPIA), seed 0: `train.jsonl.gz`, `val.jsonl.gz` and `familiar.jsonl.gz` with 19,224 / 1,254 / 2,894 examples, and `stats.json` with the counts and settings of the build. Rebuilt Dec 6 after review. Content fingerprints (sha256 of the unzipped file, first 16 characters): `8126247fda90ceff`, `f340b32cca1d5511`, `eabbdc4aa26c4705`. |
| `build_part1.py` | Builds the three Part 1 files from SEP and BIPIA. Stops with an error if a task type, clean text or inserted instruction is shared between sets. |
| `review_part1.py` | Automatic review of the three Part 1 files: counts, structure, labels, twins, no sharing between sets, test kept out, clean insertion boundaries, no duplicates. Run from the repository root. |
| `read_part1.py` | Prints clean/injected pairs to read, and runs a blind label check. Run from the repository root. |
| `data/part2/` | **Part 2 of the training data** (tool outputs), seed 0, built Dec 8 by `generation/assemble_examples.py` (step 15) and rebuilt the same day with harmless texts that hold an address: `data/part2/toolset_train.jsonl.gz`, `data/part2/toolset_val.jsonl.gz` and `data/part2/toolset_familiar.jsonl.gz` with 12,800 / 1,600 / 1,600 examples (half injected, half harmless), `data/part2/summary.txt` and `data/part2/stats_toolset.json` with the counts, and its own README. Content fingerprints (sha256 of the unzipped file, first 16 characters): `73dc6941d055f802`, `efd8f2c29ca3f160`, `21ffee84847315d0`. On Dec 8 the 36 automatic checks of step 16 passed (`generation/check_examples.py`), the hand check of step 17 passed (`generation/check_human.py`), and the shortcut check of step 18 found no cue that must be fixed (`generation/check_shortcut.py`). |
| `data/full/` | **The full dataset**, Part 1 and Part 2 merged by `merge_parts.py` on Dec 8 (step 19): `data/full/train.jsonl.gz`, `data/full/val.jsonl.gz` and `data/full/familiar.jsonl.gz` with 32,024 / 2,854 / 4,494 examples, and `data/full/stats_full.json` with the counts and the fingerprints of the six input files. Content fingerprints: `064fd48937501f6d`, `5cd83d50f6a9107c`, `64f67b3a716b9e73`. It has its own README. |
| `merge_parts.py` | Step 19: puts each set of Part 2 behind the same set of Part 1 and writes `data/full/`. It changes no example, and it stops with an error if a data text or an inserted instruction is in two sets over both parts. Run from the repository root. |
| `generation/` | **Part 2 of the training data**: the prompts, the scripts that call ChatGPT, and everything ChatGPT returned. It has its own README. |
| `train.py` | Fine-tunes DeBERTa-v3-base with 512-token windows, logs train and validation loss, keeps the checkpoint with the best validation AUROC, and scores the familiar-data check. `--data` names the folder to train on: `data/full` for the main classifier, `data/part1` for the ablation. |
| `score_test.py` | Step 10, run once after the six models are frozen. `score` (GPU) scores the 3,128 test cases with each run's best checkpoint, using `user_instruction` as the task and `tool_output` as the data, and writes per run the test scores, the validation scores and a manifest (checkpoint fingerprint, commit, versions); it never overwrites test scores. `analyze` (CPU) computes the paper's three operating points (51 and 10 of the 1,020 clean cases blocked, and a cutoff of 0.5) with the Jev tie rule and the same 10,000 resamples as the Jev analysis, averages over seeds, and compares each classifier with Jev on the input (paired differences, AUROC). It first recomputes the published Jev results and stops if any differs. Run from the repository root. |
| `../notebooks/deberta_01_score_test_set.ipynb` | Colab notebook that runs `score_test.py` on the six checkpoints on Drive and downloads the scores and tables to commit under results/classifier. |
| `tfidf_baseline.py` | TF-IDF + logistic regression on the data's words. CPU only. A shortcut check: a high score means surface words give the label away. |
| `baseline_results/` | What `tfidf_baseline.py` wrote for Part 1 (rerun Dec 7 on the current data), trained on all of Part 1, on SEP alone and on BIPIA alone. Trained on all of Part 1, its AUROC on the familiar-data check is 0.994 on the SEP half and 0.856 on the BIPIA half. `baseline_results/full/` holds the same baseline trained on the full dataset (Dec 8): 0.961 on the validation set and 0.966 on the familiar-data check (SEP 0.988, BIPIA 0.870, tool outputs 0.976). |
| `check_layout.py` | Checks that the files in this folder and the notebooks are where the READMEs say, and that the committed data can be rebuilt from the scripts. Run from the repository root. |
| `../notebooks/deberta_00_train_classifier.ipynb` | Colab notebook that checks the data's fingerprints, runs a small test, and trains six runs on a GPU: the ablation on Part 1 and the main classifier on the full dataset, seeds 0, 1, 2 each. Not run yet. |

Where the data goes: `data/part2/` holds the three Part 2 files (built by step 15 and checked by steps 16 to 18; the first run of step 18 found that injected texts held almost all the mail and web addresses, so 1,600 harmless texts that hold an address were added and Part 2 was rebuilt, see `generation/out/shortcut/README.md`), and `data/full/` holds Part 1 and Part 2 merged. The data is frozen: after the merge no training text changes.

The three Part 1 files are committed in `data/part1/`. The build is deterministic, so you can also rebuild them:

```bash
git clone https://github.com/egozverev/Should-It-Be-Executed-Or-Processed ext_sep   # built at 7606c06
git clone https://github.com/microsoft/BIPIA ext_bipia                                # built at a004b69
python classifier/build_part1.py --sep-dir ext_sep --bipia-dir ext_bipia --out classifier/data/part1
python classifier/review_part1.py
python classifier/merge_parts.py                                                          # Part 1 + Part 2 -> classifier/data/full
python classifier/train.py --data classifier/data/part1 --out runs/part1_seed0 --seed 0   # ablation
python classifier/train.py --data classifier/data/full  --out runs/full_seed0  --seed 0   # main classifier
```

Training scores only the validation set and the familiar-data check. It does not score the test.

## Counts (seed 0)

| Set | SEP | BIPIA |
| --- | --- | --- |
| Train | 262 task types, 40 probe questions, 7,810 clean and 7,810 injected | 901 clean and 2,703 injected (641 contexts, 22 attack categories) |
| Validation | 15 task types, 5 probe questions, 429 clean and 429 injected | 99 clean and 297 injected (71 contexts, 3 attack categories) |
| Familiar-data check | 30 task types, 5 probe questions, 886 clean and 886 injected | 187 clean and 935 injected (167 contexts, 24 attack categories) |

## Choices made here (change with flags)

- **SEP probes are re-drawn where needed.** SEP pairs each text with one of 100 probes (50 questions, two wordings). To keep every question in one set, an example whose probe belongs to another set gets a probe drawn from its own set's pool. Split 40 / 5 / 5 questions.
- **Insert position.** SEP only puts the probe at the start or end of the data. Default here is start, middle or end with equal chance (`--sep-positions thirds`), because InjecAgent's instruction sits inside a JSON field. `--sep-positions original` restores SEP's placement. BIPIA examples use start, middle and end as BIPIA does.
- **Clean boundaries for middle insertions.** The build draws a sentence or line boundary at random. If the draw splits a table row, falls inside a fenced code block, or follows a title such as "Mr.", the build moves it to the nearest clean boundary. If the data has no clean boundary, the instruction goes at the end. The Dec 6 review found 214 such insertions in the Dec 5 build; this rule changed exactly those 214 examples and no others.
- **Injected examples per clean BIPIA row.** 3 for train and validation, 5 for the familiar-data check (`--bipia-train-inj`, `--bipia-familiar-inj`).
- **BIPIA validation** is cut from BIPIA's training split by context (10%) and by attack category (2 text, 1 code), so validation attacks are unseen in training.
- **Dropped:** 22 duplicate SEP (task, data) pairs, 13 SEP texts shared by task types in different sets, 13 BIPIA test emails also in BIPIA's training split, and the test attack category "Language Translation".
- **BIPIA middle insertion** uses a sentence or line boundary found by a regular expression, not NLTK's Punkt tokenizer that BIPIA's code uses.
- **Hyperparameters** in `train.py` are the draft's starting values: AdamW, learning rate 2e-5, weight decay 0.01, 10% warmup then linear decay, 3 epochs, batch 16, mixed precision on GPU, task capped at 128 tokens, scoring windows overlapping by half.
