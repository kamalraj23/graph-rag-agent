# Dataset Download

```
cd datasets/

# Download HotpotQA dev set (for testing, ~44MB)
wget http://curtis.ml.cmu.edu/datasets/hotpot/hotpot_dev_distractor_v1.json
```

## Multi-Agent Module HotpotQA Evaluation Script Usage

Script path: `test/hotpot_multi_agent_eval.py`

Usage steps:
1. Ensure HotpotQA dataset has been downloaded (default path is `datasets/hotpot_dev_distractor_v1.json`).
2. Configure required LLM environment variables (e.g., `OPENAI_API_KEY`).
3. Execute example command in project root directory:
   ```
   python test/hotpot_multi_agent_eval.py --limit 20 --retrieval-top-k 5 \
       --report-type short_answer --llm-eval --predictions outputs/hotpot_predictions.json
   ```
   Main parameter descriptions:
   - `--dataset`: HotpotQA dataset JSON path (default `datasets/hotpot_dev_distractor_v1.json`).
   - `--limit`: Only evaluate first N samples, default is all.
   - `--retrieval-top-k`: Number of paragraphs returned by TF-IDF retrieval.
   - `--report-type`: Reporter output type, options: `short_answer` or `long_document`.
   - `--llm-eval`: Enable LLM to judge answer correctness.
   - `--predictions`: Output file path to save predictions and metrics.
