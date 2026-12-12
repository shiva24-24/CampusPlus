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

from app.core.config import settings
from app.models import VALID_DEPARTMENTS

logger = logging.getLogger(__name__)
_LOAD_LOCK = threading.Lock()


@dataclass(frozen=True)
class AIAnalysisResult:
    """Outputs produced by the CampusPulse local AI analysis pipeline."""

    department: str
    clear_problem_description: str
    problem_category: str
    priority: str


class LocalComplaintModels:
    """Container holding the locally trained classifier and summarizer models."""

    def __init__(self) -> None:
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        clf_dir = settings.MODELS_DIR / "department_classifier"
        sum_dir = settings.MODELS_DIR / "problem_summarizer"

        if not clf_dir.exists() or not sum_dir.exists():
            raise FileNotFoundError(
                f"Trained models not found in {settings.MODELS_DIR}. "
                "Run `python scripts/train_models.py` first."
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
            problem_category=infer_problem_category(cleaned_input, department),
            priority=infer_priority(cleaned_input),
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
    if "mental" in candidate or "counsel" in candidate or "wellbeing" in candidate:
        return "Mental Health Support Department"
    if "finance" in candidate or "fee" in candidate:
        return "Finance Department"
    if "hostel" in candidate or "dorm" in candidate:
        return "Hostel Administration Department"
    return "Technical Support Department"


_CATEGORY_RULES: dict[str, list[tuple[str, tuple[str, ...]]]] = {
    "Mental Health Support Department": [
        (
            "Academic Stress",
            (
                "exam",
                "study",
                "studies",
                "concentrat",
                "grade",
                "cgpa",
                "gpa",
                "assignment",
                "deadline",
                "academic",
                "backlog",
                "semester",
                "thesis",
                "presentation",
                "placement",
            ),
        ),
        (
            "Sleep Difficulties",
            ("sleep", "insomnia", "nightmare", "restless at night", "wake up"),
        ),
        (
            "Loneliness & Isolation",
            (
                "lonely",
                "loneliness",
                "isolat",
                "no friends",
                "nobody to talk",
                "homesick",
                "left out",
                "disconnected",
                "alone",
            ),
        ),
        (
            "Emotional Distress",
            (
                "cry",
                "crying",
                "sad",
                "empty",
                "emotional",
                "heartbroken",
                "depress",
                "low mood",
                "hopeless",
                "grief",
            ),
        ),
        (
            "Personal Coping Support",
            (
                "family",
                "relationship",
                "personal problem",
                "conflict",
                "cope",
                "coping",
                "breakup",
                "argument",
            ),
        ),
        (
            "Stress & Anxiety",
            ("anxious", "anxiety", "panic", "overwhelm", "nervous", "worried", "stress"),
        ),
        (
            "Counselling Request",
            ("counsellor", "counselor", "counselling", "counseling", "therapist", "guide me"),
        ),
    ],
    "Finance Department": [
        ("Scholarship & Stipend", ("scholarship", "stipend", "fellowship", "concession", "waiver")),
        ("Refund & Overcharge", ("refund", "duplicate", "double", "overcharg", "excess")),
        ("Fee & Fine Dispute", ("fine", "penalty", "late fee", "tuition", "fee")),
        ("Payment & Receipt Issue", ("receipt", "challan", "transaction", "portal", "invoice")),
    ],
    "Technical Support Department": [
        ("Network & Wi-Fi", ("wifi", "wi-fi", "internet", "network", "lan", "router", "bandwidth")),
        ("Lab & Classroom IT", ("projector", "audio", "lab", "pc", "computer", "printer", "monitor")),
        ("Portal & Account Access", ("lms", "portal", "login", "password", "moodle", "email", "sso")),
    ],
    "Hostel Administration Department": [
        ("Mess & Dining", ("mess", "food", "dining", "canteen", "breakfast", "dinner")),
        ("Water & Plumbing", ("water", "plumbing", "tap", "leak", "bathroom", "washroom", "drain")),
        ("Electrical & Room Maintenance", ("electric", "fan", "light", "ac", "power", "socket", "switch", "bed", "door")),
        ("Hostel Hygiene & Facilities", ("clean", "housekeep", "pest", "laundry", "security", "mosquito")),
    ],
}

_URGENT_KEYWORDS = (
    "suicide",
    "self-harm",
    "self harm",
    "kill myself",
    "end my life",
    "harm myself",
    "emergency",
    "crisis",
    "immediate danger",
    "short circuit",
    "fire",
    "flooding",
)

_HIGH_PRIORITY_KEYWORDS = (
    "panic attack",
    "chest tightness",
    "hopeless",
    "breaking down",
    "cannot cope",
    "can't cope",
    "haven't slept in days",
    "unable to sleep for days",
    "severely depressed",
    "urgent",
    "exam tomorrow",
    "deadline today",
)


def infer_problem_category(text: str, department: str) -> str:
    lowered = text.lower()
    for category, keywords in _CATEGORY_RULES.get(department, []):
        if any(kw in lowered for kw in keywords):
            return category
    if department == "Mental Health Support Department":
        return "Mental Health Support"
    return "General Support"


def infer_priority(text: str) -> str:
    lowered = text.lower()
    if any(kw in lowered for kw in _URGENT_KEYWORDS):
        return "Urgent"
    if any(kw in lowered for kw in _HIGH_PRIORITY_KEYWORDS):
        return "High"
    return "Normal"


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
    """Analyze a student complaint using local DistilBERT + Flan-T5 models."""
    return _get_local_models().predict(complaint_text)
