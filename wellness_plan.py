"""
Wellness plan engine — goal-based yoga plan recommendations.

UI-free: used by both the desktop app and the Streamlit web app.
Pose names match config/pose_library.json exactly so plans integrate with
pose detection, the pose library, and guided sessions.
"""

from __future__ import annotations

from typing import Dict, List

GOALS = [
    "Weight Loss",
    "Flexibility",
    "Stress Relief",
    "Strength & Stamina",
    "Posture Correction",
    "Balance & Focus",
    "General Fitness",
]

LEVELS = ["Beginner", "Intermediate", "Advanced"]
MINUTES_OPTIONS = [10, 20, 30]

_HOLD_BY_LEVEL = {"Beginner": 15, "Intermediate": 30, "Advanced": 45}
_POSES_BY_MINUTES = {10: 4, 20: 6, 30: 8}

_WARMUP = ["Mountain Pose", "Cat Pose", "Cow Pose"]
_COOLDOWN = ["Child's Pose", "Supine Twist", "Easy Pose"]

_GOAL_DATA: Dict[str, Dict] = {
    "Weight Loss": {
        "description": (
            "A dynamic, calorie-burning practice. These poses engage large "
            "muscle groups, raise your heart rate, and build lean muscle — "
            "which boosts your metabolism even at rest."
        ),
        "benefits": [
            "Burns calories through active, flowing poses",
            "Builds lean muscle that increases resting metabolism",
            "Improves digestion and reduces stress-related eating",
            "Boosts energy and cardiovascular endurance",
        ],
        "poses": {
            "Beginner": [
                "Sun Salutation A", "Chair Pose", "High Lunge",
                "Plank Pose", "Downward Dog", "Bridge Pose",
            ],
            "Intermediate": [
                "Sun Salutation A", "Warrior I", "Warrior II", "Chair Pose",
                "Boat Pose", "Side Plank", "Extended Side Angle", "High Lunge",
            ],
            "Advanced": [
                "Sun Salutation A", "Warrior III", "Boat Pose", "Side Plank",
                "Wheel Pose", "Crow Pose", "Chair Pose", "Half Moon Pose",
            ],
        },
        "schedule": {
            "Monday": "Full session (all poses, 2 rounds)",
            "Tuesday": "Light walk + 5 min Sun Salutation A",
            "Wednesday": "Full session (all poses, 2 rounds)",
            "Thursday": "Rest or gentle stretching",
            "Friday": "Full session (all poses, 2 rounds)",
            "Saturday": "Longest session — add 1 extra round",
            "Sunday": "Rest and recovery",
        },
        "tips": [
            "Flow between poses quickly to keep your heart rate up",
            "Practice on an empty stomach (2-3 hours after eating)",
            "Combine with a balanced diet for best results",
            "Stay hydrated before and after the session",
        ],
    },
    "Flexibility": {
        "description": (
            "A deep-stretching practice that gradually lengthens tight "
            "muscles, opens hips and shoulders, and increases your range "
            "of motion. Consistency matters more than intensity here."
        ),
        "benefits": [
            "Lengthens tight hamstrings, hips, and back muscles",
            "Reduces risk of injury in daily activities and sports",
            "Relieves muscle tension and stiffness",
            "Improves circulation and joint health",
        ],
        "poses": {
            "Beginner": [
                "Forward Fold", "Seated Forward Bend", "Downward Dog",
                "Garland Pose", "Puppy Pose", "Supine Twist",
            ],
            "Intermediate": [
                "Forward Fold", "Triangle Pose", "Revolved Triangle",
                "Fish Pose", "Half Moon Pose", "Seated Forward Bend",
                "Garland Pose", "Puppy Pose",
            ],
            "Advanced": [
                "Camel Pose", "Wheel Pose", "Lotus Pose", "Revolved Triangle",
                "Half Moon Pose", "Fish Pose", "Seated Forward Bend", "Forward Fold",
            ],
        },
        "schedule": {
            "Monday": "Lower body focus (folds, lunges)",
            "Tuesday": "Upper body & spine (twists, backbends)",
            "Wednesday": "Full session (all poses)",
            "Thursday": "Gentle repeat of tightest areas",
            "Friday": "Full session (all poses)",
            "Saturday": "Long holds — add 15s to every pose",
            "Sunday": "Rest",
        },
        "tips": [
            "Never bounce in a stretch — ease in slowly with your breath",
            "Exhale as you deepen into each pose",
            "Warm up first; stretching cold muscles risks injury",
            "Expect visible progress in 3-4 weeks of daily practice",
        ],
    },
    "Stress Relief": {
        "description": (
            "A calming, restorative practice that activates your "
            "parasympathetic nervous system — lowering cortisol, slowing "
            "your heart rate, and quieting a busy mind."
        ),
        "benefits": [
            "Lowers cortisol (the stress hormone)",
            "Improves sleep quality and reduces anxiety",
            "Slows heart rate and deepens breathing",
            "Builds mental clarity and emotional resilience",
        ],
        "poses": {
            "Beginner": [
                "Child's Pose", "Easy Pose", "Happy Baby",
                "Supine Twist", "Puppy Pose", "Forward Fold",
            ],
            "Intermediate": [
                "Child's Pose", "Fish Pose", "Seated Forward Bend",
                "Bridge Pose", "Happy Baby", "Supine Twist", "Easy Pose",
            ],
            "Advanced": [
                "Lotus Pose", "Shoulder Stand", "Fish Pose", "Child's Pose",
                "Seated Forward Bend", "Bridge Pose", "Supine Twist",
            ],
        },
        "schedule": {
            "Monday": "Evening session before bed",
            "Tuesday": "5-minute morning breathing in Easy Pose",
            "Wednesday": "Full session (all poses, slow pace)",
            "Thursday": "Evening session before bed",
            "Friday": "Full session (all poses, slow pace)",
            "Saturday": "Long relaxation — double all hold times",
            "Sunday": "Gentle morning session",
        },
        "tips": [
            "Practice in a quiet, dimly lit space",
            "Breathe in for 4 counts, out for 6 — longer exhales calm the mind",
            "An evening practice improves sleep significantly",
            "Close your eyes during holds when balance allows",
        ],
    },
    "Strength & Stamina": {
        "description": (
            "A power-building practice using your own body weight. These "
            "poses fire up your core, arms, and legs while training the "
            "endurance to hold strong positions longer every week."
        ),
        "benefits": [
            "Builds functional, full-body strength without weights",
            "Develops core stability and protects the lower back",
            "Increases muscular endurance and stamina",
            "Improves bone density through weight-bearing holds",
        ],
        "poses": {
            "Beginner": [
                "Plank Pose", "Chair Pose", "Locust Pose",
                "Bridge Pose", "High Lunge", "Downward Dog",
            ],
            "Intermediate": [
                "Plank Pose", "Side Plank", "Boat Pose", "Warrior II",
                "Warrior III", "Goddess Pose", "Chair Pose", "Locust Pose",
            ],
            "Advanced": [
                "Crow Pose", "Headstand", "Wheel Pose", "Side Plank",
                "Boat Pose", "Warrior III", "Goddess Pose", "Plank Pose",
            ],
        },
        "schedule": {
            "Monday": "Core focus (plank variations, boat)",
            "Tuesday": "Rest or light stretching",
            "Wednesday": "Legs focus (warriors, chair, goddess)",
            "Thursday": "Rest or light stretching",
            "Friday": "Full session (all poses)",
            "Saturday": "Challenge day — hold each pose 10s longer",
            "Sunday": "Rest and recovery",
        },
        "tips": [
            "Quality over duration — perfect alignment builds strength safely",
            "Add 5 seconds to your holds every week",
            "Rest days are when muscle actually grows — don't skip them",
            "Engage your core in every single pose",
        ],
    },
    "Posture Correction": {
        "description": (
            "A practice that reverses the effects of sitting and screen "
            "time. These poses strengthen your back, open your chest and "
            "shoulders, and retrain your spine into healthy alignment."
        ),
        "benefits": [
            "Reverses rounded shoulders and forward head posture",
            "Strengthens the back muscles that hold you upright",
            "Opens chest and hip flexors tightened by sitting",
            "Reduces neck and lower back pain",
        ],
        "poses": {
            "Beginner": [
                "Mountain Pose", "Cobra Pose", "Sphinx Pose",
                "Locust Pose", "Bridge Pose", "Cow Pose",
            ],
            "Intermediate": [
                "Mountain Pose", "Eagle Pose", "Fish Pose", "Warrior I",
                "Cobra Pose", "Locust Pose", "Bridge Pose",
            ],
            "Advanced": [
                "Camel Pose", "Dancer Pose", "Wheel Pose", "Fish Pose",
                "Eagle Pose", "Locust Pose", "Mountain Pose",
            ],
        },
        "schedule": {
            "Monday": "Morning session before work",
            "Tuesday": "Desk-break: 2 min Mountain Pose hourly",
            "Wednesday": "Full session (all poses)",
            "Thursday": "Desk-break: chest openers",
            "Friday": "Full session (all poses)",
            "Saturday": "Full session + extra backbends",
            "Sunday": "Rest",
        },
        "tips": [
            "Check your posture in a mirror during Mountain Pose",
            "Practice after long sitting sessions, not just mornings",
            "Imagine a string pulling the crown of your head upward",
            "Strengthen the back AND stretch the front — both matter",
        ],
    },
    "Balance & Focus": {
        "description": (
            "A concentration-building practice. Balancing poses force your "
            "mind into the present moment, sharpen focus, and strengthen "
            "the small stabilizer muscles most workouts miss."
        ),
        "benefits": [
            "Sharpens concentration and mental presence",
            "Strengthens ankles, knees, and core stabilizers",
            "Reduces fall risk and improves coordination",
            "Trains patience and a calm reaction to wobbles",
        ],
        "poses": {
            "Beginner": [
                "Mountain Pose", "Tree Pose", "Chair Pose",
                "High Lunge", "Downward Dog", "Easy Pose",
            ],
            "Intermediate": [
                "Tree Pose", "Eagle Pose", "Warrior III",
                "Half Moon Pose", "Chair Pose", "High Lunge",
            ],
            "Advanced": [
                "Dancer Pose", "Crow Pose", "Headstand", "Warrior III",
                "Half Moon Pose", "Eagle Pose", "Tree Pose",
            ],
        },
        "schedule": {
            "Monday": "Standing balance series",
            "Tuesday": "Focus drills — eyes closed Mountain Pose",
            "Wednesday": "Full session (all poses)",
            "Thursday": "Repeat your hardest 3 poses",
            "Friday": "Full session (all poses)",
            "Saturday": "Challenge — hold each balance 10s longer",
            "Sunday": "Rest",
        },
        "tips": [
            "Fix your gaze on one unmoving point (a 'drishti')",
            "Wobbling is the training — don't get frustrated",
            "Practice near a wall for safety on new poses",
            "A strong exhale steadies a shaky balance",
        ],
    },
    "General Fitness": {
        "description": (
            "A balanced all-round practice combining strength, flexibility, "
            "balance, and relaxation. Perfect if you want overall health, "
            "energy, and a sustainable daily habit."
        ),
        "benefits": [
            "Balanced improvement in strength, flexibility, and balance",
            "Boosts daily energy and mood",
            "Low-impact and safe for every age",
            "Builds a sustainable lifelong fitness habit",
        ],
        "poses": {
            "Beginner": [
                "Sun Salutation A", "Tree Pose", "Chair Pose",
                "Cobra Pose", "Bridge Pose", "Forward Fold",
            ],
            "Intermediate": [
                "Sun Salutation A", "Warrior II", "Triangle Pose", "Boat Pose",
                "Eagle Pose", "Fish Pose", "Bridge Pose", "Forward Fold",
            ],
            "Advanced": [
                "Sun Salutation A", "Warrior III", "Crow Pose", "Camel Pose",
                "Half Moon Pose", "Wheel Pose", "Boat Pose", "Seated Forward Bend",
            ],
        },
        "schedule": {
            "Monday": "Strength poses",
            "Tuesday": "Flexibility poses",
            "Wednesday": "Full session (all poses)",
            "Thursday": "Balance poses",
            "Friday": "Full session (all poses)",
            "Saturday": "Your choice — favorite poses",
            "Sunday": "Rest or gentle stretching",
        },
        "tips": [
            "Same time every day builds the habit fastest",
            "Track your progress on the Dashboard weekly",
            "Listen to your body — soreness is OK, pain is not",
            " 10 consistent minutes beats 60 occasional minutes",
        ],
    },
}


def build_plan(goal: str, level: str, minutes: int) -> Dict:
    """Build a personalized plan for a goal, experience level, and daily time."""
    goal = goal if goal in _GOAL_DATA else "General Fitness"
    level = level if level in _HOLD_BY_LEVEL else "Beginner"
    minutes = minutes if minutes in _POSES_BY_MINUTES else 20

    data = _GOAL_DATA[goal]
    hold = _HOLD_BY_LEVEL[level]
    n_poses = _POSES_BY_MINUTES[minutes]
    main = data["poses"][level][:n_poses]

    return {
        "goal": goal,
        "level": level,
        "minutes": minutes,
        "description": data["description"],
        "benefits": data["benefits"],
        "warmup": list(_WARMUP),
        "main": [(name, hold) for name in main],
        "cooldown": list(_COOLDOWN),
        "weekly_schedule": data["schedule"],
        "tips": data["tips"],
    }


def format_plan_text(plan: Dict) -> str:
    """Readable multi-section text for the plan display."""
    lines = [
        f"YOUR PERSONALIZED PLAN — {plan['goal'].upper()}",
        f"Level: {plan['level']}   |   Daily time: {plan['minutes']} minutes",
        "",
        "WHY THIS PLAN",
        plan["description"],
        "",
        "WHAT YOU'LL GAIN",
    ]
    lines += [f"  • {b}" for b in plan["benefits"]]

    lines += ["", "DAILY SESSION", "", "  Warm-up (2-3 min):"]
    lines += [f"    - {p}" for p in plan["warmup"]]
    lines += ["", f"  Main poses (hold each {plan['main'][0][1]}s, repeat 2 rounds):"]
    lines += [f"    {i}. {name}  —  {hold}s hold" for i, (name, hold) in enumerate(plan["main"], 1)]
    lines += ["", "  Cool-down (2-3 min):"]
    lines += [f"    - {p}" for p in plan["cooldown"]]

    lines += ["", "WEEKLY SCHEDULE"]
    lines += [f"  {day}: {what}" for day, what in plan["weekly_schedule"].items()]

    lines += ["", "COACH TIPS"]
    lines += [f"  • {t}" for t in plan["tips"]]

    lines += [
        "",
        "HOW TO PRACTICE WITH THE APP",
        "  1. Open Live Trainer and start your webcam",
        "  2. Press 'Start Guided' to be guided through your plan poses",
        "  3. Hold each pose until the timer completes — the app checks your form",
        "  4. Check the Dashboard weekly to watch your accuracy improve",
    ]
    return "\n".join(lines)
