"""
memory/memory_store.py
-----------------------
STEP 8 — Memory System
Loads and saves learner profile to JSON so user identity
and learning history persist across sessions.
"""

import json
import os
from datetime import datetime

PROFILE_PATH = os.path.join(
    os.path.dirname(__file__), "..", "data", "learner_profile.json"
)


def load_profile() -> dict:
    """
    Load learner profile from JSON file.
    Returns default profile if file does not exist yet.
    """
    if os.path.exists(PROFILE_PATH):
        with open(PROFILE_PATH, "r") as f:
            return json.load(f)
    return {
        "name":           None,
        "level":          "beginner",
        "topics_covered": [],
        "weak_areas":     [],
        "preferred_role": "instructor",
        "sessions":       0,
        "last_seen":      None
    }


def save_profile(profile: dict) -> None:
    """Save learner profile to JSON file."""
    profile["last_seen"] = datetime.now().strftime("%Y-%m-%d %H:%M")
    profile["sessions"] = profile.get("sessions", 0) + 1
    os.makedirs(os.path.dirname(PROFILE_PATH), exist_ok=True)
    with open(PROFILE_PATH, "w") as f:
        json.dump(profile, f, indent=2)


def add_topic(profile: dict, topic: str) -> None:
    """Mark a topic as covered in the learner profile."""
    if topic not in profile["topics_covered"]:
        profile["topics_covered"].append(topic)


def add_weak_area(profile: dict, topic: str) -> None:
    """Flag a topic as a weak area for the learner."""
    if topic not in profile["weak_areas"]:
        profile["weak_areas"].append(topic)


def get_greeting(profile: dict) -> str:
    """
    Returns a personalized greeting based on stored profile.
    New users get a welcome message; returning users get a recap.
    """
    if not profile["name"]:
        return "Hi! I don't think we've met. What is your name?"

    name = profile["name"]
    sessions = profile["sessions"]
    topics = profile["topics_covered"]

    if sessions == 0:
        return f"Hi {name}! Welcome to ByteGuru. Let's begin your CS learning journey."

    recap = f"Welcome back, {name}! This is session {sessions + 1}."
    if topics:
        last = topics[-1]
        recap += f" Last time you studied: {last}."
    if profile["weak_areas"]:
        weak = ", ".join(profile["weak_areas"][-2:])
        recap += f" Areas to review: {weak}."
    return recap


if __name__ == "__main__":
    print("=== STEP 8: Memory System Demo ===\n")

    profile = load_profile()
    print("Loaded profile:", json.dumps(profile, indent=2))

    if not profile["name"]:
        profile["name"] = "Aaditya"

    add_topic(profile, "Binary Search Trees")
    add_topic(profile, "Time Complexity Analysis")
    add_weak_area(profile, "Deadlock conditions")

    print("\nGreeting:", get_greeting(profile))
    save_profile(profile)
    print("\nProfile saved.")
    print("Saved profile:", json.dumps(profile, indent=2))
