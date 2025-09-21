#!/usr/bin/env python3
"""
Generate unique OpenAI chat-format datasets for symptom-data.

Outputs:
  - datasets/symptom-data/train/train.jsonl (N examples)
  - datasets/symptom-data/validation/validation.jsonl (N_val examples)
  - datasets/symptom-data/test/test.jsonl (N_test examples)

Deterministic variations over symptoms, durations, modifiers, and safety advice.
"""

import json
from pathlib import Path
from itertools import product


SYSTEM = (
    "You are a careful medical assistant. Provide general guidance and red-flag safety advice. "
    "Always remind to consult a clinician for specific concerns."
)

SYMPTOMS = [
    ("headache", ["mild nausea", "light sensitivity", "poor sleep", "after screen time"]),
    ("cough", ["yellow phlegm", "dry at night", "low-grade fever", "chest discomfort"]),
    ("rash", ["itchy forearm", "after hiking", "with small blisters", "between toes"]),
    ("stomach upset", ["mild cramping", "after dining out", "nausea no vomiting", "after spicy food"]),
    ("back pain", ["after lifting boxes", "stiff on bending", "after prolonged sitting", "morning stiffness"]),
    ("chest tightness", ["on stairs", "on brisk walks", "intermittent", "with mild shortness of breath"]),
    ("anxiety", ["panic during presentations", "racing heart", "trembling", "sweating in crowds"]),
    ("sore throat", ["hoarseness after shouting", "no fever", "with runny nose", "post-nasal drip in mornings"]),
    ("ear discomfort", ["after swimming", "fullness post flight", "muffled hearing", "child tugging ear"]),
    ("allergies", ["sneezing around dust", "itchy eyes in pollen season", "runny nose in garage", "pet dander sensitivity"]),
]

DURATIONS = ["since this morning", "for 1 day", "for 2 days", "for 3 days", "for a week"]

RED_FLAG_TEMPLATE = (
    "Seek urgent care for severe or worsening symptoms like high fever, severe pain, difficulty breathing, "
    "confusion, or new neurologic changes."
)


def craft_user(symptom: str, modifier: str, duration: str) -> str:
    return f"I have {symptom} {duration}, with {modifier}. What should I do?"


def craft_assistant(symptom: str) -> str:
    base = {
        "headache": "This can reflect tension or migraine patterns. Try hydration, rest, limited screen exposure, and OTC analgesics as labeled.",
        "cough": "This may be a viral or bacterial airway irritation. Rest, fluids, and symptomatic care may help.",
        "rash": "This could be contact irritation or fungal involvement. Cleanse gently, avoid scratching, and consider antihistamines or topical creams as directed.",
        "stomach upset": "Likely mild gastroenteritis or irritation. Emphasize oral rehydration, bland foods, and rest.",
        "back pain": "Likely a muscular strain/overuse. Use alternating ice/heat, gentle mobility, and OTC analgesics per guidance.",
        "chest tightness": "Because chest symptoms can be cardiac or pulmonary, arrange prompt clinical evaluation.",
        "anxiety": "These episodes may represent panic/anxiety. Practice slow breathing and consider therapy consultation.",
        "sore throat": "Irritation or viral URI is possible. Fluids, lozenges, and voice rest may help.",
        "ear discomfort": "Eustachian dysfunction or swimmer's ear is possible. Keep ears dry and consider saline or drying drops.",
        "allergies": "Allergic triggers likely. Reduce exposure, use saline rinses and non-drowsy antihistamines as directed.",
    }
    return base.get(symptom, "General supportive care may help.") + " " + RED_FLAG_TEMPLATE


def write_jsonl(path: Path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")


def generate(n_train: int = 100, n_val: int = 10, n_test: int = 40):
    combos = []
    for (symptom, mods) in SYMPTOMS:
        for mod, duration in product(mods, DURATIONS):
            combos.append((symptom, mod, duration))

    # Make deterministic and abundant
    rows = []
    for i, (symptom, mod, duration) in enumerate(combos):
        user = craft_user(symptom, mod, duration)
        assistant = craft_assistant(symptom)
        rows.append({
            "messages": [
                {"role": "system", "content": SYSTEM},
                {"role": "user", "content": user},
                {"role": "assistant", "content": assistant},
            ]
        })
        if len(rows) >= (n_train + n_val + n_test):
            break

    train = rows[:n_train]
    val = rows[n_train:n_train + n_val]
    test = rows[n_train + n_val:n_train + n_val + n_test]

    write_jsonl(Path("datasets/symptom-data/train/train.jsonl"), train)
    write_jsonl(Path("datasets/symptom-data/validation/validation.jsonl"), val)
    write_jsonl(Path("datasets/symptom-data/test/test.jsonl"), test)


if __name__ == "__main__":
    generate()
