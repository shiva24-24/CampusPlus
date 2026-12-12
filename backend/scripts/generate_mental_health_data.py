"""Generate 1,000 diverse Mental Health Support rows and merge into complaints_dataset.csv."""

import csv
import random
from pathlib import Path

DATA_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "complaints_dataset.csv"
DEPARTMENT = "Mental Health Support Department"
SEED = 2026

PREFIXES = [
    "",
    "Hi, ",
    "Hello, ",
    "Good morning, ",
    "Sir/Ma'am, ",
    "Hey team, ",
    "Please help, ",
    "Urgent: ",
    "I need confidential support: ",
    "Reaching out for guidance: ",
]

SUFFIXES = [
    "",
    " Please guide me.",
    " I need someone to talk to.",
    " Can I schedule a counselling session soon?",
    " Kindly help me book a support slot.",
    " It has been affecting my daily routine.",
    " I would appreciate a confidential session.",
    " Please let me know when a counsellor is available.",
]

TEMPLATES = [
    # 1. Academic pressure
    (
        "I have a lot of academic pressure because of my {exam_ctx}. I am unable to concentrate on my studies, and I feel stressed every day",
        "Student is experiencing academic pressure from {exam_ctx}, causing daily stress and difficulty concentrating.",
    ),
    (
        "the pressure to maintain my CGPA during {semester} is overwhelming me and making me dread attending classes",
        "Student feels overwhelmed by academic pressure to maintain CGPA during {semester}, affecting class engagement.",
    ),
    (
        "I am falling behind on my {subject_ctx} and feel paralyzed by fear of failing this semester",
        "Student is experiencing severe academic stress and fear of failure while falling behind on {subject_ctx}.",
    ),
    (
        "ever since {exam_ctx} were announced, my mind goes blank whenever I sit down to study and I feel constant pressure",
        "Student reports academic stress and inability to focus since {exam_ctx} were announced.",
    ),
    (
        "heavy coursework deadlines and back-to-back assessments in {semester} are burning me out mentally",
        "Student is experiencing academic burnout from heavy coursework deadlines and back-to-back assessments in {semester}.",
    ),
    # 2. Stress and anxiety
    (
        "I have been experiencing persistent stress and anxiety for {duration}, especially before {trigger_ctx}",
        "Student is experiencing persistent stress and anxiety for {duration}, particularly triggered by {trigger_ctx}.",
    ),
    (
        "my heart races and I feel panicky whenever I have to face {trigger_ctx}, and I cannot calm my thoughts",
        "Student experiences acute anxiety and panic symptoms before {trigger_ctx}.",
    ),
    (
        "constant worrying about my future and placements has left me mentally exhausted and restless for {duration}",
        "Student reports mental exhaustion and persistent anxiety regarding future plans and placements over {duration}.",
    ),
    (
        "I feel keyed up and overwhelmed almost every day and struggle to manage my stress levels on campus",
        "Student is struggling to manage daily stress and feeling persistently overwhelmed on campus.",
    ),
    (
        "whenever deadlines stack up, I get sudden waves of anxiety and chest tightness that make it hard to function",
        "Student experiences intense anxiety episodes and physical stress symptoms when academic deadlines accumulate.",
    ),
    # 3. Emotional distress
    (
        "I have been feeling emotionally drained and breaking down easily for {duration} without knowing how to cope",
        "Student is experiencing ongoing emotional distress and frequent tearfulness over {duration}.",
    ),
    (
        "lately I feel deeply discouraged, low on energy, and emotionally overwhelmed by everything happening around me",
        "Student reports low mood, emotional exhaustion, and feeling overwhelmed.",
    ),
    (
        "I have lost interest in hobbies and classes for {duration} and feel an ongoing sense of heaviness",
        "Student is experiencing emotional distress, loss of motivation, and persistent low mood for {duration}.",
    ),
    (
        "going through a very difficult emotional phase right now and finding it hard to keep up with normal student life",
        "Student is experiencing emotional distress that is interfering with daily academic and campus routines.",
    ),
    (
        "I feel hopeless and emotionally worn out after recent setbacks and need emotional support from a professional",
        "Student reports emotional exhaustion and discouragement following recent setbacks and requests professional support.",
    ),
    # 4. Loneliness and isolation
    (
        "I feel very lonely and isolated in {campus_ctx} and struggle to connect with classmates or peers",
        "Student is experiencing loneliness and social isolation in {campus_ctx} and difficulty connecting with peers.",
    ),
    (
        "being away from home in {campus_ctx} has made me feel completely alone and homesick for {duration}",
        "Student reports severe homesickness and feelings of isolation while staying in {campus_ctx} for {duration}.",
    ),
    (
        "I spend most weekends alone in my room feeling disconnected from everyone on campus",
        "Student is experiencing social disconnection and prolonged loneliness on campus.",
    ),
    (
        "since joining {semester}, I haven't found a supportive friend group and feel left out in group activities",
        "Student feels isolated and socially excluded since starting {semester}.",
    ),
    (
        "the loneliness I feel on campus is starting to affect my confidence and willingness to go to lectures",
        "Student reports that campus loneliness is negatively impacting confidence and class attendance.",
    ),
    # 5. Difficulty coping with personal problems
    (
        "I am having difficulty coping with {personal_ctx} and it is severely affecting my mental peace and focus",
        "Student is having difficulty coping with {personal_ctx}, impacting mental well-being and focus.",
    ),
    (
        "a recent {personal_ctx} has left me distracted and unable to stay emotionally balanced during {semester}",
        "Student is struggling to maintain emotional balance during {semester} due to {personal_ctx}.",
    ),
    (
        "trying to handle {personal_ctx} alongside university coursework is becoming too heavy to manage alone",
        "Student feels overwhelmed trying to balance {personal_ctx} alongside university coursework.",
    ),
    (
        "personal issues involving {personal_ctx} are weighing on my mind all day and hurting my academic performance",
        "Student reports personal distress related to {personal_ctx} that is affecting academic performance.",
    ),
    # 6. Sleep difficulties related to stress
    (
        "I am having severe sleep difficulties for {duration} because racing thoughts about {trigger_ctx} keep me awake all night",
        "Student is experiencing stress-related sleep difficulties and racing thoughts about {trigger_ctx} for {duration}.",
    ),
    (
        "stress and overthinking prevent me from falling asleep before 3 AM, leaving me exhausted during morning classes",
        "Student reports stress-induced insomnia and daytime exhaustion affecting morning classes.",
    ),
    (
        "I wake up repeatedly at night feeling anxious about {exam_ctx} and cannot get restful sleep",
        "Student experiences fragmented sleep and nighttime anxiety related to {exam_ctx}.",
    ),
    (
        "my sleep cycle has completely collapsed due to constant mental tension and academic worry over {duration}",
        "Student reports severe sleep disruption caused by ongoing mental tension and academic worry for {duration}.",
    ),
    # 7. Requests to speak with a counsellor
    (
        "I would like to speak with a campus counsellor in private to discuss {concern_topic} and get coping strategies",
        "Student requests a confidential counselling session to discuss {concern_topic} and learn coping strategies.",
    ),
    (
        "requesting an appointment slot with a mental health counsellor this week because I need guidance managing {concern_topic}",
        "Student requests a mental health counselling appointment slot for guidance in managing {concern_topic}.",
    ),
    (
        "could a counsellor meet with me for a one-on-one support session regarding {concern_topic}",
        "Student requests a one-on-one counselling support session regarding {concern_topic}.",
    ),
    (
        "I need professional counselling advice to work through {concern_topic} before things get worse",
        "Student seeks professional counselling advice to address {concern_topic} proactively.",
    ),
]

EXAM_CTXS = [
    "upcoming mid-semester exams",
    "upcoming final examinations",
    "internal assessments and viva",
    "backlog clearance exams",
    "competitive placement tests",
    "end-semester practicals",
]

SEMESTERS = [
    "this semester",
    "my 3rd semester",
    "my 5th semester",
    "my final year",
    "this academic term",
]

SUBJECT_CTXS = [
    "core engineering assignments",
    "lab project submissions",
    "thesis research work",
    "multiple technical courses",
    "heavy syllabus revisions",
]

DURATIONS = [
    "the past two weeks",
    "almost a month",
    "several days",
    "the last three weeks",
    "this entire month",
]

TRIGGER_CTXS = [
    "class presentations",
    "graded quizzes",
    "faculty evaluations",
    "lab vivas",
    "campus interviews",
    "upcoming exams",
]

CAMPUS_CTXS = [
    "the college hostel",
    "my residential wing",
    "campus life",
    "the department",
]

PERSONAL_CTXS = [
    "family stress at home",
    "a painful personal breakup",
    "family health worries",
    "conflict in personal relationships",
    "a recent family bereavement",
    "financial and personal pressures at home",
]

CONCERN_TOPICS = [
    "academic pressure and burnout",
    "persistent stress and anxiety",
    "emotional overwhelm and low mood",
    "loneliness and adjusting to campus",
    "stress-related sleep problems",
    "personal difficulties affecting studies",
]


def main() -> None:
    rng = random.Random(SEED)

    existing_rows = []
    with DATA_PATH.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row["department"] != DEPARTMENT:
                existing_rows.append(row)

    # Ensure existing 3,000 rows are preserved intact
    assert len(existing_rows) == 3000, f"Expected 3000 base rows, found {len(existing_rows)}"

    seen_texts = {r["complaint_text"].strip().lower() for r in existing_rows}
    new_rows = []

    # Include the user's canonical example explicitly as CMP-3001
    canonical_text = (
        "I have a lot of academic pressure because of my upcoming exams. "
        "I am unable to concentrate on my studies, and I feel stressed every day. "
        "I need someone to guide me."
    )
    canonical_summary = (
        "Student is experiencing academic pressure from upcoming exams, "
        "causing daily stress and difficulty concentrating."
    )
    seen_texts.add(canonical_text.lower())
    new_rows.append(
        {
            "complaint_id": "CMP-3001",
            "complaint_text": canonical_text,
            "department": DEPARTMENT,
            "clear_problem_description": canonical_summary,
        }
    )

    idx = 3002
    attempts = 0
    while len(new_rows) < 1000 and attempts < 20000:
        attempts += 1
        tmpl_in, tmpl_out = rng.choice(TEMPLATES)
        subs = {
            "exam_ctx": rng.choice(EXAM_CTXS),
            "semester": rng.choice(SEMESTERS),
            "subject_ctx": rng.choice(SUBJECT_CTXS),
            "duration": rng.choice(DURATIONS),
            "trigger_ctx": rng.choice(TRIGGER_CTXS),
            "campus_ctx": rng.choice(CAMPUS_CTXS),
            "personal_ctx": rng.choice(PERSONAL_CTXS),
            "concern_topic": rng.choice(CONCERN_TOPICS),
        }

        body = tmpl_in.format(**subs)
        summary = tmpl_out.format(**subs)

        prefix = rng.choice(PREFIXES)
        suffix = rng.choice(SUFFIXES)
        if not prefix and body:
            body_formatted = body[0].upper() + body[1:]
        else:
            body_formatted = body

        full_text = f"{prefix}{body_formatted}."
        if suffix:
            full_text += suffix

        norm_key = full_text.strip().lower()
        if norm_key in seen_texts:
            continue
        seen_texts.add(norm_key)

        new_rows.append(
            {
                "complaint_id": f"CMP-{idx:04d}",
                "complaint_text": full_text,
                "department": DEPARTMENT,
                "clear_problem_description": summary[0].upper() + summary[1:],
            }
        )
        idx += 1

    assert len(new_rows) == 1000, f"Only generated {len(new_rows)} unique rows"

    all_rows = existing_rows + new_rows
    with DATA_PATH.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "complaint_id",
                "complaint_text",
                "department",
                "clear_problem_description",
            ],
        )
        writer.writeheader()
        writer.writerows(all_rows)

    print(
        f"Updated {DATA_PATH} successfully: {len(all_rows)} total rows "
        f"(+{len(new_rows)} {DEPARTMENT} rows)."
    )


if __name__ == "__main__":
    main()
