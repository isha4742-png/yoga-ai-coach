# Yoga AI — Pose Detection & Smart Coaching

An AI-powered yoga assistant that detects your pose in real time, scores your form, and coaches you with visual + voice feedback. The project ships **two apps built on the same core engines**:

- **Desktop app** (CustomTkinter) — full-featured real-time trainer with webcam, voice coach, analytics, session recording/replay, and more. Entry point: `main.py`
- **Web app** (Streamlit) — lightweight photo/snapshot analysis, pose library, and progress dashboard. Entry point: `streamlit_app.py`

---

## Table of Contents

- [Features](#features)
- [Tech Stack](#tech-stack)
- [Architecture](#architecture)
- [Project Structure](#project-structure)
- [Supported Poses (41)](#supported-poses-41)
- [How It Works](#how-it-works)
- [Installation](#installation)
- [Running the Apps](#running-the-apps)
- [Authentication & Security](#authentication--security)
- [Training the ML Models](#training-the-ml-models)
- [Building a Windows Executable](#building-a-windows-executable)
- [Data & Config Files](#data--config-files)
- [Feature Matrix: Desktop vs Web](#feature-matrix-desktop-vs-web)

---

## Features

| Feature | Description |
|---|---|
| **Real-time pose detection** | Live webcam tracking using MediaPipe Pose (33 landmarks, 13 key joints used) |
| **Photo analysis** | Upload an image (or webcam snapshot in the web app) for instant form analysis |
| **Pose auto-recognition** | Rule-based angle matching + optional ML classifier identifies which pose you're doing |
| **Form feedback** | Joint-angle comparison against ideal ranges with specific correction messages |
| **Form error detection** | Detects bent knees, rounded back, dropped shoulders, leaning torso, poor balance — with severity levels |
| **ML quality score** | RandomForest regressor scores your pose 0–100 |
| **Stability tracking** | 30-frame sliding window measures body sway, balance fluctuation, and steadiness |
| **Body heatmaps** | Color-coded scores for 7 body regions (head, neck, shoulders, arms, back, hips, legs) |
| **Voice feedback (TTS)** | Non-blocking spoken corrections via `pyttsx3` |
| **Voice AI coach** | Ask questions by voice (SpeechRecognition + Google Web Speech API); the coach answers from your performance data |
| **Safety monitoring** | Flags hyperextended knees/elbows and excessive spine bending; events logged to SQLite |
| **Camera calibration** | Pre-session checks for joint visibility, body centering, and camera distance |
| **Session recording & replay** | Record practice sessions frame-by-frame and replay them with skeleton overlay |
| **Session heatmap analysis** | Post-session per-body-region score breakdown |
| **Pose comparison** | Side-by-side comparison of your skeleton vs reference templates |
| **Analytics dashboard** | Matplotlib charts: daily practice, weekly accuracy, monthly progress, pose distribution |
| **AI coach insights** | Personalized insights — weak/strong poses, trends, recommendations |
| **Pose recommendations** | Suggested next poses, daily routines, and weekly plans |
| **Guided practice sessions** | Step-by-step guided sequences in the desktop app |
| **Goal-based personal plans ("My Plan")** | The app asks *why* you practice (weight loss, flexibility, stress relief, strength, posture, balance, general fitness), your level, and daily time — then builds a personalized plan: warm-up, main poses with hold times, cool-down, weekly schedule, and coach tips. One click starts a guided practice of your plan |
| **Progress tracking** | SQLite-backed history of sessions, scores, stability, and safety events |
| **Authentication** | Sign-in / sign-up / password reset with PBKDF2 hashing, lockout, and admin role |
| **Admin panel** | User management for admin accounts (desktop) |

---

## Tech Stack

| Layer | Technology |
|---|---|
| Language | Python 3 |
| Pose estimation | [MediaPipe Pose](https://developers.google.com/mediapipe) (`model_complexity=1`, smoothed landmarks) |
| Computer vision | OpenCV (`opencv-python` desktop / `opencv-python-headless` web) |
| Machine learning | scikit-learn (RandomForestClassifier + RandomForestRegressor), joblib |
| Desktop UI | CustomTkinter (modern dark UI) with legacy Tkinter fallback |
| Web UI | Streamlit |
| Charts | Matplotlib |
| Text-to-speech | pyttsx3 |
| Speech-to-text | SpeechRecognition + PyAudio (Google Web Speech API) |
| Data / storage | SQLite (`yoga_progress.db`), JSON (`users.json`, config files), Pandas, NumPy |
| Imaging | Pillow |
| Packaging | PyInstaller (`YogaAI.spec`) |

---

## Architecture

```
Desktop:   main.py ──► ui/auth (CustomTkinter login) ──► ModernYogaShell + CtkUIAdapter ──► YogaAIApp (app.py)
Web:       streamlit run streamlit_app.py ──► auth page ──► Analyze / Library / Dashboard

                         Both share the same core engines:
   pose_detector ─ angle_utils ─ feedback_engine ─ scoring_engine ─ pose_library
   pose_rules ─ error_detection ─ stability_engine ─ quality_model ─ ui/auth/service
```

Pipeline for every frame/image:

```
Camera/Image ► MediaPipe Pose ► 13 key landmarks ► smoothing ► joint angles (angle_utils)
            ► pose recognition (rules / ML) ► feedback + error detection ► quality score
            ► skeleton overlay (OpenCV) ► voice feedback ► SQLite progress logging
```

---

## Project Structure

```
├── main.py                        # Desktop entry point (auth → app launch)
├── app.py                         # YogaAIApp — desktop business-logic controller
├── streamlit_app.py               # Streamlit web app (auth, analyze, library, dashboard)
│
├── pose_detector.py               # MediaPipe Pose wrapper + landmark smoothing
├── angle_utils.py                 # Joint angle math (knees, elbows, shoulders, hips, spine)
├── skeleton_drawer.py             # OpenCV skeleton/angle/feedback overlay renderer
├── pose_library.py                # Pose metadata service (loads config/pose_library.json)
├── pose_rules.py                  # Ideal joint-angle ranges + deviation helpers
│
├── ml_model.py                    # Trains pose CLASSIFIER (RandomForestClassifier)
├── quality_model.py               # Trains pose QUALITY model (RandomForestRegressor, 0–100)
├── pose_quality_model.joblib      # Saved quality model (auto-trained on first run if missing)
├── sample_pose_data.csv           # Sample angle data for training the classifier
│
├── feedback_engine.py             # Rule + ML feedback and pose recognition
├── error_detection.py             # Form error detector (severity + corrections)
├── scoring_engine.py              # Unified scoring (rules + ML + stability)
├── stability_engine.py            # Body sway / balance tracking
├── heatmap_engine.py              # 7-region body heatmaps
├── safety_monitor.py              # Injury-prevention checks (hyperextension etc.)
├── comparison_engine.py           # Live vs reference skeleton comparison
├── coach_engine.py                # Personalized coaching insights
├── recommendation_engine.py       # Pose / routine / weekly-plan recommendations
├── wellness_plan.py               # Goal-based plan engine (My Plan: 7 goals × 3 levels)
│
├── analytics_engine.py            # Analytics model (metrics + Matplotlib charts)
├── analytics_controller.py        # Analytics MVC controller
├── analytics_view.py              # Analytics dashboard view (Tkinter)
│
├── session_recorder.py            # Records frames during practice
├── session_store.py               # SQLite store for recorded sessions/frames
├── replay_engine.py               # Session playback (play/pause/seek)
├── session_analysis_controller.py # Post-session heatmap analysis controller
├── session_analysis_view.py       # Post-session analysis view
├── progress_store.py              # SQLite store for sessions, stability, safety events
│
├── audio_feedback.py              # Non-blocking TTS feedback (pyttsx3)
├── calibration.py                 # Webcam calibration checks
├── app_paths.py                   # PyInstaller-safe resource & data paths
│
├── ui/
│   ├── ctk_shell.py               # CustomTkinter shell (sidebar: Dashboard, My Plan,
│   │                              #   Live Trainer, Analytics, History, Coach, Settings)
│   ├── ctk_adapter.py             # Bridges YogaAIApp callbacks → CTk widgets
│   ├── analytics_panel.py         # Embedded Matplotlib charts
│   ├── theme.py / formatters.py   # Design tokens & display formatting
│   ├── auth_ctk.py                # Auth entry wrapper
│   └── auth/                      # Modern auth UI (login, signup, forgot password,
│                                  #   branding panel, glass components) + service.py backend
│
├── voice_ai/
│   ├── speech_to_text.py          # Mic capture (SpeechRecognition + Google API)
│   ├── text_to_speech.py          # Voice-coach TTS
│   └── conversation_manager.py    # Keyword Q&A coach over your performance data
│
├── config/
│   ├── pose_library.json          # 41-pose catalog (angles, benefits, mistakes, variations)
│   └── reference_pose_landmarks.json  # Reference skeletons for comparison (6 poses)
│
├── requirements.txt               # Web app deps (Streamlit Cloud reads this)
├── requirements-desktop.txt       # Desktop app deps
├── packages.txt                   # System libs for Streamlit Cloud (libgl1, libglib2.0-0)
├── YogaAI.spec                    # PyInstaller build spec
├── users.json.example             # Template for the user store
└── yoga_progress.db               # SQLite database (created at runtime)
```

---

## Supported Poses (41)

Defined in `config/pose_library.json` with difficulty, ideal joint angles, benefits, common mistakes, and variations:

**Standing:** Mountain, Tree, Warrior I, Warrior II, Warrior III, Triangle, Extended Side Angle, Revolved Triangle, Half Moon, Chair, Forward Fold, Low Lunge, High Lunge, Goddess, Garland, Eagle, Dancer

**Arm balance / core:** Plank, Side Plank, Boat, Crow

**Backbends / prone:** Cobra, Sphinx, Locust, Bridge, Wheel, Camel, Fish, Cow

**Seated / floor:** Child's Pose, Puppy, Cat, Seated Forward Bend, Easy Pose, Lotus, Happy Baby, Supine Twist

**Inversions:** Downward Dog, Shoulder Stand, Headstand

**Flows:** Sun Salutation A

Reference skeleton templates (for side-by-side comparison) exist for 6 poses: Mountain, Tree, Warrior I, Warrior II, Triangle, Downward Dog.

---

## How It Works

1. **Detection** — `pose_detector.py` wraps MediaPipe Pose (lite model, `model_complexity=1`). Each frame yields 13 key landmarks (nose, shoulders, elbows, wrists, hips, knees, ankles), smoothed over a 5-frame moving average. Confidence = average landmark visibility.
2. **Angles** — `angle_utils.py` computes knee, elbow, shoulder, hip, and spine angles via vector math on landmark triplets.
3. **Recognition** — `feedback_engine.recognize_pose()` matches measured angles against ideal ranges from `pose_rules.py`; an optional RandomForest classifier (`pose_classifier.joblib`) can also vote.
4. **Feedback** — angle deviations + `error_detection.py` produce specific corrections ("Straighten your front knee", "Lift your chest"), drawn on-frame by `skeleton_drawer.py` and optionally spoken by `audio_feedback.py`.
5. **Scoring** — `scoring_engine.py` blends rule-based quality, the ML quality regressor (51 features: 39 normalized landmark coords + 9 angles), and temporal stability into a 0–100 score.
6. **Persistence** — sessions, stability records, and safety events go to SQLite (`yoga_progress.db`) via `progress_store.py` / `session_store.py`, powering the analytics dashboard, coach insights, and recommendations.

---

## Installation

Requires **Python 3.9+** (3.10/3.11 recommended for MediaPipe compatibility).

```bash
git clone <repo-url>
cd Yoga-Pose-Detection-main

python -m venv venv
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate
```

### Desktop app

```bash
pip install -r requirements-desktop.txt
```

Includes: `opencv-python`, `mediapipe`, `numpy`, `pillow`, `scikit-learn`, `joblib`, `pandas`, `pyttsx3`, `matplotlib`, `customtkinter`, `SpeechRecognition`, `PyAudio`.

> On Windows, if `PyAudio` fails to install: `pip install pipwin && pipwin install pyaudio`.

### Web app

```bash
pip install -r requirements.txt
```

Includes: `streamlit`, `opencv-python-headless`, `mediapipe`, `numpy`, `pillow`, `scikit-learn`, `joblib`, `pandas`.

For **Streamlit Community Cloud**, `requirements.txt` and `packages.txt` (system libs `libgl1`, `libglib2.0-0`) are picked up automatically.

---

## Running the Apps

### Desktop

```bash
python main.py            # opens the sign-in window
python main.py --signup   # opens directly to sign-up
```

After login, the CustomTkinter shell opens with sidebar pages: **Dashboard, My Plan, Live Trainer, Analytics, History, Coach, Settings**.

- **First login** lands on **My Plan**: answer three questions (your goal, experience level, minutes per day) and press *Create My Plan* to get a personalized plan — warm-up, main poses with hold times, cool-down, a weekly schedule, and coach tips. *Start Guided Practice* takes the plan straight to the Live Trainer. Your answers are saved to your profile, so the plan is restored on every login.
- On **Live Trainer**, start the webcam, pick a pose (or let auto-detect identify it), and follow on-screen + voice corrections.

### Web

```bash
streamlit run streamlit_app.py
```

Sign in (or create an account), then use:

- **My Plan** — answer the goal questionnaire and get your personalized plan (shared with the desktop app via your profile)
- **Analyze Pose** — upload a photo or take a camera snapshot for instant feedback
- **Pose Library** — browse all 41 poses with benefits, mistakes, and variations
- **Dashboard** — basic progress metrics and charts

---

## Authentication & Security

Both apps share the same backend (`ui/auth/service.py`):

- Users stored in `users.json` (see `users.json.example` for the shape)
- Passwords hashed with **PBKDF2-HMAC-SHA256** (100,000 iterations, per-user salt); legacy plaintext passwords are auto-migrated to hashes on first login
- **Lockout:** 5 failed attempts → 60-second cooldown per email
- **Password rules:** minimum 6 characters with at least one letter and one number
- **Roles:** `user` (default) and `admin` — the first login bootstraps an admin if none exists; admins get a user-management panel in desktop Settings
- **Password reset** available in both apps; **remember-me** stores the last email in `.yoga_auth_prefs.json`
- **Wellness profile:** each user's My Plan answers (goal, level, minutes/day) are stored on their record in `users.json` and shared between the desktop and web apps

---

## Training the ML Models

Two independent scikit-learn models:

| Model | Algorithm | Output | Used for |
|---|---|---|---|
| Pose classifier | `RandomForestClassifier` | `pose_classifier.joblib` | Recognizing *which* pose you're in |
| Quality regressor | `RandomForestRegressor` (200 trees, depth 16) + `StandardScaler` | `pose_quality_model.joblib` | Scoring *how well* you're doing it (0–100) |

```bash
# Train the pose classifier on angle data
python ml_model.py --csv-path sample_pose_data.csv

# Train the quality model from a CSV...
python quality_model.py --csv-path sample_pose_data.csv

# ...or let it auto-generate synthetic training data from the ideal-angle
# rules in config/pose_library.json (this also happens automatically on
# first run if pose_quality_model.joblib is missing)
python quality_model.py
```

---

## Building a Windows Executable

A PyInstaller spec is included:

```bash
pip install pyinstaller
pyinstaller YogaAI.spec
```

Produces `dist/YogaAI/YogaAI.exe` (windowed, one-dir build) bundling `config/`, auth assets, the quality model, sample data, and MediaPipe/CustomTkinter/Matplotlib resources. `app_paths.py` resolves bundled resources and writable data paths so the exe works outside the source tree.

---

## Data & Config Files

| File | Purpose |
|---|---|
| `config/pose_library.json` | Master pose catalog — edit this to add or tune poses (ideal angles, benefits, mistakes) |
| `config/reference_pose_landmarks.json` | Normalized reference skeletons used by the comparison engine |
| `users.json` | User accounts (created at runtime; never commit real user data) |
| `.yoga_auth_prefs.json` | Remember-me email preference |
| `yoga_progress.db` | SQLite database — practice sessions, stability records, safety events, recorded session frames |
| `pose_quality_model.joblib` | Trained quality model bundle (regressor + scaler + feature order) |
| `sample_pose_data.csv` | Sample angle features + labels for classifier training |

---

## Feature Matrix: Desktop vs Web

| Feature | Desktop | Web (Streamlit) |
|---|:---:|:---:|
| Real-time webcam detection | Yes | No (snapshot only) |
| Photo upload analysis | Yes | Yes |
| Pose auto-recognition | Yes | Yes |
| Rule-based feedback + error detection | Yes | Yes |
| ML quality score | Yes | Yes |
| Stability tracking | Yes | No |
| Voice feedback (TTS) | Yes | No |
| Voice AI coach (speech Q&A) | Yes | No |
| Camera calibration | Yes | No |
| Safety monitoring | Yes | No |
| Session recording / replay | Yes | No |
| Session heatmap analysis | Yes | No |
| Pose comparison vs reference | Yes | No |
| Full analytics dashboard | Yes | Basic |
| Coach insights + recommendations | Yes | No |
| Guided practice sessions | Yes | No |
| Goal-based personal plans (My Plan) | Yes | Yes |
| Start guided practice from plan | Yes | No |
| Pose library browser | Yes | Yes |
| Progress tracking (SQLite) | Yes | Yes |
| Admin user management | Yes | No |
