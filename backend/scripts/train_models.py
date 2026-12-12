"""Train CampusPulse local NLP models on GPU using the 3,000-row dataset.

Trains two models and saves them under backend/trained_models/:
1. department_classifier (distilbert-base-uncased) -> identifies responsible department
2. problem_summarizer (google/flan-t5-small) -> generates clear_problem_description
"""

from __future__ import annotations

import csv
import gc
import json
import os
import random
import time
from pathlib import Path

import numpy as np
import torch
from sklearn.metrics import accuracy_score, classification_report, f1_score
from sklearn.model_selection import train_test_split
from torch.utils.data import DataLoader, Dataset
from transformers import (
    AutoModelForSeq2SeqLM,
    AutoModelForSequenceClassification,
    AutoTokenizer,
    get_linear_schedule_with_warmup,
)

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR.parent / "data" / "complaints_dataset.csv"
MODELS_DIR = BASE_DIR / "trained_models"
CLASSIFIER_DIR = MODELS_DIR / "department_classifier"
SUMMARIZER_DIR = MODELS_DIR / "problem_summarizer"
METRICS_PATH = MODELS_DIR / "training_metrics.json"

DEPARTMENTS = [
    "Finance Department",
    "Technical Support Department",
    "Hostel Administration Department",
    "Mental Health Support Department",
]
LABEL2ID = {label: idx for idx, label in enumerate(DEPARTMENTS)}
ID2LABEL = {idx: label for idx, label in enumerate(DEPARTMENTS)}

SEED = 42


def set_seed(seed: int = SEED) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def load_dataset(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        raise FileNotFoundError(f"Dataset not found at {path}")
    with path.open("r", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    valid_rows = [
        r for r in rows
        if r.get("complaint_text")
        and r.get("department") in LABEL2ID
        and r.get("clear_problem_description")
    ]
    if not valid_rows:
        raise ValueError("No valid rows found in dataset.")
    return valid_rows


class ClassifierDataset(Dataset):
    def __init__(self, texts: list[str], labels: list[int], tokenizer, max_len: int = 192):
        self.encodings = tokenizer(
            texts,
            truncation=True,
            padding="max_length",
            max_length=max_len,
            return_tensors="pt",
        )
        self.labels = torch.tensor(labels, dtype=torch.long)

    def __len__(self) -> int:
        return len(self.labels)

    def __getitem__(self, idx: int) -> dict[str, torch.Tensor]:
        return {
            "input_ids": self.encodings["input_ids"][idx],
            "attention_mask": self.encodings["attention_mask"][idx],
            "labels": self.labels[idx],
        }


class SummarizerDataset(Dataset):
    def __init__(
        self,
        inputs: list[str],
        targets: list[str],
        tokenizer,
        max_input_len: int = 192,
        max_target_len: int = 96,
    ):
        self.model_inputs = tokenizer(
            inputs,
            truncation=True,
            padding="max_length",
            max_length=max_input_len,
            return_tensors="pt",
        )
        labels = tokenizer(
            targets,
            truncation=True,
            padding="max_length",
            max_length=max_target_len,
            return_tensors="pt",
        )["input_ids"]
        # Mask padding tokens so loss ignores them
        labels[labels == tokenizer.pad_token_id] = -100
        self.labels = labels

    def __len__(self) -> int:
        return self.labels.shape[0]

    def __getitem__(self, idx: int) -> dict[str, torch.Tensor]:
        return {
            "input_ids": self.model_inputs["input_ids"][idx],
            "attention_mask": self.model_inputs["attention_mask"][idx],
            "labels": self.labels[idx],
        }


def train_classifier(
    train_rows: list[dict[str, str]],
    val_rows: list[dict[str, str]],
    device: torch.device,
) -> dict:
    model_name = "distilbert-base-uncased"
    print(f"\n[1/2] Training Department Classifier ({model_name}) on {device}...")
    start_t = time.time()

    tokenizer = AutoTokenizer.from_pretrained(model_name)
    model = AutoModelForSequenceClassification.from_pretrained(
        model_name,
        num_labels=len(DEPARTMENTS),
        id2label=ID2LABEL,
        label2id=LABEL2ID,
    ).to(device)

    train_ds = ClassifierDataset(
        [r["complaint_text"] for r in train_rows],
        [LABEL2ID[r["department"]] for r in train_rows],
        tokenizer,
    )
    val_ds = ClassifierDataset(
        [r["complaint_text"] for r in val_rows],
        [LABEL2ID[r["department"]] for r in val_rows],
        tokenizer,
    )

    train_loader = DataLoader(train_ds, batch_size=16, shuffle=True)
    val_loader = DataLoader(val_ds, batch_size=32, shuffle=False)

    epochs = 4
    optimizer = torch.optim.AdamW(model.parameters(), lr=3e-5, weight_decay=0.01)
    total_steps = len(train_loader) * epochs
    scheduler = get_linear_schedule_with_warmup(
        optimizer,
        num_warmup_steps=max(1, int(0.1 * total_steps)),
        num_training_steps=total_steps,
    )
    use_amp = device.type == "cuda"
    scaler = torch.amp.GradScaler("cuda", enabled=use_amp)

    best_f1 = -1.0
    best_acc = 0.0
    best_report = {}

    CLASSIFIER_DIR.mkdir(parents=True, exist_ok=True)

    for epoch in range(1, epochs + 1):
        model.train()
        total_loss = 0.0
        for batch in train_loader:
            optimizer.zero_grad()
            input_ids = batch["input_ids"].to(device)
            attention_mask = batch["attention_mask"].to(device)
            labels = batch["labels"].to(device)

            with torch.amp.autocast("cuda", enabled=use_amp):
                outputs = model(
                    input_ids=input_ids,
                    attention_mask=attention_mask,
                    labels=labels,
                )
                loss = outputs.loss

            scaler.scale(loss).backward()
            scaler.step(optimizer)
            scaler.update()
            scheduler.step()
            total_loss += loss.item()

        # Validation
        model.eval()
        preds, truths = [], []
        with torch.no_grad():
            for batch in val_loader:
                input_ids = batch["input_ids"].to(device)
                attention_mask = batch["attention_mask"].to(device)
                logits = model(input_ids=input_ids, attention_mask=attention_mask).logits
                preds.extend(torch.argmax(logits, dim=-1).cpu().tolist())
                truths.extend(batch["labels"].tolist())

        acc = accuracy_score(truths, preds)
        macro_f1 = f1_score(truths, preds, average="macro")
        avg_loss = total_loss / len(train_loader)
        print(
            f"  Epoch {epoch}/{epochs} | train_loss={avg_loss:.4f} | "
            f"val_acc={acc:.4f} | val_f1={macro_f1:.4f}"
        )

        if macro_f1 >= best_f1:
            best_f1 = macro_f1
            best_acc = acc
            best_report = classification_report(
                truths, preds, target_names=DEPARTMENTS, output_dict=True
            )
            model.save_pretrained(CLASSIFIER_DIR)
            tokenizer.save_pretrained(CLASSIFIER_DIR)

    elapsed = round(time.time() - start_t, 2)
    print(
        f"Saved best Department Classifier to {CLASSIFIER_DIR} "
        f"(val_acc={best_acc:.4f}, val_f1={best_f1:.4f}, time={elapsed}s)"
    )

    del model, optimizer, scheduler, train_ds, val_ds
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()

    return {
        "base_model": model_name,
        "val_accuracy": round(best_acc, 4),
        "val_macro_f1": round(best_f1, 4),
        "training_seconds": elapsed,
        "classification_report": best_report,
    }


def _token_f1(pred: str, ref: str) -> float:
    p_tokens = pred.lower().split()
    r_tokens = ref.lower().split()
    if not p_tokens or not r_tokens:
        return 0.0
    common = set(p_tokens) & set(r_tokens)
    if not common:
        return 0.0
    prec = sum(min(p_tokens.count(t), r_tokens.count(t)) for t in common) / len(p_tokens)
    rec = sum(min(p_tokens.count(t), r_tokens.count(t)) for t in common) / len(r_tokens)
    return (2 * prec * rec) / (prec + rec) if (prec + rec) > 0 else 0.0


def train_summarizer(
    train_rows: list[dict[str, str]],
    val_rows: list[dict[str, str]],
    device: torch.device,
) -> dict:
    model_name = "google/flan-t5-small"
    print(f"\n[2/2] Training Problem Description Model ({model_name}) on {device}...")
    start_t = time.time()

    tokenizer = AutoTokenizer.from_pretrained(model_name)
    model = AutoModelForSeq2SeqLM.from_pretrained(model_name).to(device)

    prefix = "summarize complaint: "
    train_ds = SummarizerDataset(
        [prefix + r["complaint_text"] for r in train_rows],
        [r["clear_problem_description"] for r in train_rows],
        tokenizer,
    )
    val_ds = SummarizerDataset(
        [prefix + r["complaint_text"] for r in val_rows],
        [r["clear_problem_description"] for r in val_rows],
        tokenizer,
    )

    train_loader = DataLoader(train_ds, batch_size=8, shuffle=True)
    val_loader = DataLoader(val_ds, batch_size=16, shuffle=False)

    epochs = 5
    grad_accum = 2
    optimizer = torch.optim.AdamW(model.parameters(), lr=3e-4, weight_decay=0.01)
    total_steps = (len(train_loader) // grad_accum + 1) * epochs
    scheduler = get_linear_schedule_with_warmup(
        optimizer,
        num_warmup_steps=max(1, int(0.08 * total_steps)),
        num_training_steps=total_steps,
    )

    best_val_loss = float("inf")
    SUMMARIZER_DIR.mkdir(parents=True, exist_ok=True)

    for epoch in range(1, epochs + 1):
        model.train()
        total_loss = 0.0
        optimizer.zero_grad()

        for step, batch in enumerate(train_loader, start=1):
            input_ids = batch["input_ids"].to(device)
            attention_mask = batch["attention_mask"].to(device)
            labels = batch["labels"].to(device)

            outputs = model(
                input_ids=input_ids,
                attention_mask=attention_mask,
                labels=labels,
            )
            loss = outputs.loss / grad_accum
            loss.backward()
            total_loss += outputs.loss.item()

            if step % grad_accum == 0 or step == len(train_loader):
                torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                optimizer.step()
                scheduler.step()
                optimizer.zero_grad()

        # Validation loss
        model.eval()
        val_loss = 0.0
        with torch.no_grad():
            for batch in val_loader:
                outputs = model(
                    input_ids=batch["input_ids"].to(device),
                    attention_mask=batch["attention_mask"].to(device),
                    labels=batch["labels"].to(device),
                )
                val_loss += outputs.loss.item()

        avg_train_loss = total_loss / len(train_loader)
        avg_val_loss = val_loss / len(val_loader)
        print(
            f"  Epoch {epoch}/{epochs} | train_loss={avg_train_loss:.4f} | "
            f"val_loss={avg_val_loss:.4f}"
        )

        if avg_val_loss <= best_val_loss:
            best_val_loss = avg_val_loss
            model.save_pretrained(SUMMARIZER_DIR)
            tokenizer.save_pretrained(SUMMARIZER_DIR)

    # Evaluate generation quality on a 60-sample validation slice
    best_model = AutoModelForSeq2SeqLM.from_pretrained(SUMMARIZER_DIR).to(device)
    best_model.eval()
    eval_slice = val_rows[:60]
    f1_scores = []
    samples = []
    with torch.no_grad():
        for i in range(0, len(eval_slice), 16):
            chunk = eval_slice[i : i + 16]
            enc = tokenizer(
                [prefix + r["complaint_text"] for r in chunk],
                truncation=True,
                padding=True,
                max_length=192,
                return_tensors="pt",
            ).to(device)
            gen_ids = best_model.generate(
                **enc,
                max_new_tokens=80,
                num_beams=2,
                early_stopping=True,
            )
            preds = tokenizer.batch_decode(gen_ids, skip_special_tokens=True)
            for row, pred in zip(chunk, preds):
                f1_scores.append(_token_f1(pred, row["clear_problem_description"]))
                if len(samples) < 5:
                    samples.append(
                        {
                            "input": row["complaint_text"],
                            "target": row["clear_problem_description"],
                            "predicted": pred,
                        }
                    )

    avg_token_f1 = float(np.mean(f1_scores)) if f1_scores else 0.0
    elapsed = round(time.time() - start_t, 2)
    print(
        f"Saved best Summarizer to {SUMMARIZER_DIR} "
        f"(best_val_loss={best_val_loss:.4f}, val_token_f1={avg_token_f1:.4f}, time={elapsed}s)"
    )

    del model, best_model, optimizer, scheduler, train_ds, val_ds
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()

    return {
        "base_model": model_name,
        "best_val_loss": round(best_val_loss, 4),
        "val_token_f1_sample60": round(avg_token_f1, 4),
        "training_seconds": elapsed,
        "sample_predictions": samples,
    }


def main() -> None:
    set_seed(SEED)
    if not torch.cuda.is_available():
        raise RuntimeError(
            "CUDA GPU is not available in PyTorch. Please verify CUDA installation."
        )

    device = torch.device("cuda")
    gpu_name = torch.cuda.get_device_name(0)
    print(f"Using GPU: {gpu_name} (CUDA {torch.version.cuda})")

    rows = load_dataset(DATA_PATH)
    train_rows, val_rows = train_test_split(
        rows,
        test_size=0.15,
        random_state=SEED,
        stratify=[r["department"] for r in rows],
    )
    print(f"Dataset loaded: {len(rows)} rows (train={len(train_rows)}, val={len(val_rows)})")

    clf_metrics = train_classifier(train_rows, val_rows, device)
    sum_metrics = train_summarizer(train_rows, val_rows, device)

    METRICS_PATH.parent.mkdir(parents=True, exist_ok=True)
    summary = {
        "gpu": gpu_name,
        "cuda_version": torch.version.cuda,
        "dataset_rows": len(rows),
        "train_rows": len(train_rows),
        "val_rows": len(val_rows),
        "department_classifier": clf_metrics,
        "problem_summarizer": sum_metrics,
    }
    METRICS_PATH.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"\nTraining complete! Metrics saved to {METRICS_PATH}")


if __name__ == "__main__":
    main()
