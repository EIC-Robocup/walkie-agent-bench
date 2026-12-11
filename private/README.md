# private/ — answers live here, outside git

| File | What it is |
|---|---|
| `test_config.json` | random seed of the test split |
| `phrases_test.json` | held-out wording used only in the test split |
| `solution.csv` | Kaggle solution file (`id, plan, Usage`) |
| `test_labelled.csv` | same answers plus `kind` and `style`, for local reports |

Only this README is committed. Back the folder up somewhere private: if it is lost, the
test answers cannot be rebuilt. To get `solution.csv` back from the first two files:
`walkie-bench fetch && walkie-bench build test`.
