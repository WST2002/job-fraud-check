#!/usr/bin/env bash
# Wait for a training run, download it, upload the adapter privately to Kaggle, score it on the held-out set and the hand-written cases.
# Usage: bash scripts/pipeline.sh <run-name> <short-kaggle-name>
set -u
RUN=$1; SHORT=$2; K=./.venv/Scripts/kaggle; PY=./.venv/Scripts/python; export PYTHONIOENCODING=utf-8
# only a clear final status ends the wait; a network error just means "ask again"
for i in $(seq 1 300); do s=$($PY scripts/train.py status $RUN 2>&1 | tail -1); case "$s" in *" succeeded "*) break;; *" failed "*|*" cancelled "*) echo "$s"; exit 1;; *) sleep 90;; esac; done; echo "$s"
for i in 1 2 3 4 5; do $PY scripts/train.py download $RUN && break; sleep 60; done
[ -f checkpoint/$RUN/adapter_model.safetensors ] || { echo "download failed"; exit 1; }
mkdir -p kaggle/adapter-$SHORT
for f in adapter_config.json adapter_model.safetensors tokenizer.json tokenizer_config.json special_tokens_map.json chat_template.jinja; do cp checkpoint/$RUN/$f kaggle/adapter-$SHORT/; done
echo "{\"title\": \"job-fraud-adapter-$SHORT\", \"id\": \"wageeshatripathi/job-fraud-adapter-$SHORT\", \"licenses\": [{\"name\": \"apache-2.0\"}]}" > kaggle/adapter-$SHORT/dataset-metadata.json
(cd kaggle/adapter-$SHORT && ../../$K datasets create -p . 2>&1 | tail -1)
for i in $(seq 1 30); do sleep 20; s=$($K datasets status wageeshatripathi/job-fraud-adapter-$SHORT 2>&1 | tail -1); [ "$s" = "ready" ] && break; done; echo "adapter dataset: $s"
for kind in test probes; do
  src=job-fraud-check-eval; [ $kind = probes ] && src=job-fraud-check-probes
  d=kaggle/prob-$kind-$SHORT; mkdir -p $d; cp kaggle/eval/eval.py $d/eval.py
  echo "{\"id\": \"wageeshatripathi/job-fraud-prob-$kind-$SHORT\", \"title\": \"job-fraud-prob-$kind-$SHORT\", \"code_file\": \"eval.py\", \"language\": \"python\", \"kernel_type\": \"script\", \"is_private\": true, \"enable_gpu\": true, \"enable_internet\": true, \"dataset_sources\": [\"wageeshatripathi/$src\", \"wageeshatripathi/job-fraud-adapter-$SHORT\"], \"competition_sources\": [], \"kernel_sources\": []}" > $d/kernel-metadata.json
  for i in $(seq 1 120); do o=$(cd $d && ../../$K kernels push -p . 2>&1 | tail -1); case "$o" in *successfully*) echo "$kind pushed"; break;; *) sleep 45;; esac; done
done
for kind in test probes; do
  for i in $(seq 1 120); do s=$($K kernels status wageeshatripathi/job-fraud-prob-$kind-$SHORT 2>&1 | tail -1); case "$s" in *RUNNING*|*QUEUED*) sleep 45;; *) break;; esac; done
  mkdir -p kaggle/out-prob-$kind-$SHORT; (cd kaggle/out-prob-$kind-$SHORT && ../../$K kernels output wageeshatripathi/job-fraud-prob-$kind-$SHORT -p . 2>&1 | tail -1)
  grep -o "adapter attached[^\"\\\\]*\|Adapter did not attach[^\"\\\\]*" kaggle/out-prob-$kind-$SHORT/*.log | head -1
done
$PY -c "
import pandas as pd
a=pd.read_csv('kaggle/out-prob-probes-$SHORT/answers.csv'); print('$RUN hand-written cases correct:', (a.label==a.predicted).sum(), '/', len(a), '| wrong:', a[a.label!=a.predicted].id.tolist())"
$PY scripts/score.py kaggle/out-prob-test-$SHORT/answers.csv
