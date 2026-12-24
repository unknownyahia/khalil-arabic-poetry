# Running the notebooks on Kaggle

## Run the smoke test on Kaggle

Import the notebook, not the results write-up. The names are similar, and the wrong one was picked once (P-0020).

1. Get `notebooks/kaggle_t4x2_smoke_test.ipynb`: run `git pull` in the clone, or download the file from GitHub.
2. In Kaggle, go to **Create**, **Import notebook**, **File**, choose `kaggle_t4x2_smoke_test.ipynb`, then **Import**. Kaggle accepts only `.ipynb` and `.py`; a rejected file also shows a misleading "1 MB limit" message.
3. Under Session options, set **Accelerator: GPU T4 x2** and **Internet: On**. Internet needs a phone-verified account.
4. **Run All** (about 4 minutes). The last cell lists every problem. Download `smoke_report.json` from the Output panel and keep it in `docs/measurements/`.

## Run the readiness check and vocalization survey on Kaggle

1. Get `notebooks/kaggle_vocalization_survey.ipynb` (`git pull`, or download it from GitHub).
2. In Kaggle: **Create**, **Import notebook**, **File**, choose `kaggle_vocalization_survey.ipynb`, then **Import**.
3. Session options: **Accelerator: GPU T4 x2** and **Internet: On**.
4. **Run All**. From the Output panel (`/kaggle/working`), download `survey_report.json` and `survey_pools.zip`. Keep the report in `docs/measurements/`; the pools go to the verifier (`tools/measurements/`), not into Git.
