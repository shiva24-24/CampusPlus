"""Local GPU/CPU AI Agent using trained DistilBERT + Flan-T5 models."""

from __future__ import annotations

import logging
import re
import threading
from dataclasses import dataclass
from functools import lru_cache

import torch
from transformers import (
    AutoModelForSeq2SeqLM,
    AutoModelForSequenceClassification,
    AutoTokenizer,
)

from app.config import settings
from app.models import VALID_DEPARTMENTS

logger = logging.getLogger(__name__)
_LOAD_LOCK = threading.Lock()


@dataclass(frozen=True)
class AIAnalysisResult:
    """Exact two primary outputs produced by the CampusPulse AI Agent."""

    department: str
    clear_problem_description: str


class LocalComplaintModels:
    """Container holding the locally trained classifier and summarizer models."""

    def __init__(self) -> None:
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        clf_dir = settings.MODELS_DIR / "department_classifier"
        sum_dir = settings.MODELS_DIR / "problem_summarizer"

        if not clf_dir.exists() or not sum_dir.exists():
            raise FileNotFoundError(
                f"Trained models not found in {settings.MODELS_DIR}. "
                "Run `python train_models.py` first."
            )

        logger.info("Loading CampusPulse trained models onto %s...", self.device)
        self.clf_tokenizer = AutoTokenizer.from_pretrained(clf_dir)
        self.clf_model = AutoModelForSequenceClassification.from_pretrained(
            clf_dir
        ).to(self.device)
        self.clf_model.eval()

        self.sum_tokenizer = AutoTokenizer.from_pretrained(sum_dir)
        self.sum_model = AutoModelForSeq2SeqLM.from_pretrained(sum_dir).to(
            self.device
        )
        self.sum_model.eval()
        logger.info("Loaded CampusPulse trained models on %s.", self.device)

    def predict(self, complaint_text: str) -> AIAnalysisResult:
        cleaned_input = re.sub(r"\s+", " ", complaint_text).strip()

        with torch.no_grad():
            clf_enc = self.clf_tokenizer(
                cleaned_input,
                truncation=True,
                max_length=192,
                return_tensors="pt",
            ).to(self.device)
            logits = self.clf_model(**clf_enc).logits
            pred_id = int(torch.argmax(logits, dim=-1).item())
            id2label = self.clf_model.config.id2label
            raw_dept = id2label.get(pred_id) or id2label.get(str(pred_id)) or ""
            department = _normalize_department(raw_dept)

            sum_enc = self.sum_tokenizer(
                f"summarize complaint: {cleaned_input}",
                truncation=True,
                max_length=192,
                return_tensors="pt",
            ).to(self.device)
            gen_ids = self.sum_model.generate(
                **sum_enc,
                max_new_tokens=80,
                num_beams=2,
                early_stopping=True,
            )
            clear_desc = self.sum_tokenizer.decode(
                gen_ids[0], skip_special_tokens=True
            ).strip()

        if not clear_desc:
            clear_desc = _clean_fallback_summary(cleaned_input)
        elif clear_desc[-1] not in ".!?":
            clear_desc += "."

        return AIAnalysisResult(
            department=department,
            clear_problem_description=clear_desc,
        )


@lru_cache(maxsize=1)
def _get_local_models() -> LocalComplaintModels:
    with _LOAD_LOCK:
        return LocalComplaintModels()


def _normalize_department(raw_dept: str) -> str:
    candidate = (raw_dept or "").strip().lower()
    for dept in VALID_DEPARTMENTS:
        if dept.lower() == candidate:
            return dept
    if "finance" in candidate or "fee" in candidate:
        return "Finance Department"
    if "hostel" in candidate or "dorm" in candidate:
        return "Hostel Administration Department"
    return "Technical Support Department"


def _clean_fallback_summary(complaint_text: str) -> str:
    cleaned = re.sub(r"\s+", " ", complaint_text).strip()
    if cleaned and cleaned[-1] not in ".!?":
        cleaned += "."
    return cleaned[0].upper() + cleaned[1:] if cleaned else "Campus issue reported."


def preload_models() -> None:
    """Warm up the trained models at application startup if present."""
    try:
        _get_local_models()
    except FileNotFoundError as exc:
        logger.warning("%s", exc)


def analyze_complaint(complaint_text: str) -> AIAnalysisResult:
    """
    Analyze a student's complaint using the locally trained GPU/CPU models:
    1. Identified Department (DistilBERT classifier)
    2. Clear Problem Description (Flan-T5 seq2seq summarizer)
    """
    models = _get_local_models()
    return models.predict(complaint_text)
