"""
Yoga AI — Web App (Streamlit).

Reuses the desktop app's analysis engines (pose detection, angles, feedback,
scoring) and JSON auth service. Deployable on Streamlit Community Cloud.

Run locally:
    streamlit run streamlit_app.py
"""

from __future__ import annotations

import cv2
import numpy as np
import streamlit as st
from PIL import Image

from angle_utils import calculate_all_angles
from feedback_engine import FeedbackEngine, recognize_pose
from pose_detector import PoseDetector
from pose_library import PoseLibrary
from progress_store import ProgressStore
from scoring_engine import ScoringEngine
from skeleton_drawer import SkeletonDrawer
from ui.auth.service import (
    AccountLockedError,
    authenticate,
    email_exists,
    get_user_profile,
    register_user,
    reset_password,
    save_user_profile,
    validate_email,
    validate_password_strength,
)
from wellness_plan import GOALS, LEVELS, MINUTES_OPTIONS, build_plan, format_plan_text

st.set_page_config(
    page_title="Yoga AI — Pose Coach",
    page_icon="🧘",
    layout="wide",
)

PRIMARY = "#8b5cf6"


# ----------------------------------------------------------------- resources

@st.cache_resource
def get_engines():
    return {
        "detector": PoseDetector(smoothing_window=5, static_image_mode=True),
        "feedback": FeedbackEngine(),
        "drawer": SkeletonDrawer(),
        "library": PoseLibrary(),
        "store": ProgressStore(),
        "scoring": ScoringEngine(auto_train=True, progress_store=ProgressStore()),
    }


# ----------------------------------------------------------------- analysis

def analyze_image(bgr_image: np.ndarray, selected_pose: str) -> dict:
    """Run the full pose pipeline on one BGR image."""
    eng = get_engines()
    frame = bgr_image.copy()

    h, w = frame.shape[:2]
    min_side = min(h, w)
    if min_side < 480:
        scale = 480 / min_side
        frame = cv2.resize(frame, (int(w * scale), int(h * scale)))

    landmarks, confidence, _ = eng["detector"].detect(frame)
    if not landmarks:
        return {"ok": False}

    angles = calculate_all_angles(landmarks) or {}
    for joint in ("knee", "elbow", "shoulder", "hip"):
        if angles.get(joint) is None:
            angles[joint] = {}

    pose_name = (
        recognize_pose(angles, landmarks)
        if selected_pose == "Auto-Detect"
        else selected_pose
    )

    annotated = eng["drawer"].draw_skeleton(frame, landmarks)
    annotated = eng["drawer"].draw_angles(annotated, angles, landmarks)
    annotated = eng["drawer"].draw_confidence(annotated, confidence)
    annotated = eng["drawer"].draw_pose_name(annotated, pose_name)

    feedback = eng["feedback"].analyze_pose(landmarks, angles, pose_name)

    eng["scoring"].set_static_mode(True)
    scoring = eng["scoring"].evaluate(
        landmarks, angles, pose_name, detection_confidence=confidence
    )
    eng["scoring"].set_static_mode(False)

    return {
        "ok": True,
        "annotated": annotated,
        "confidence": confidence,
        "pose_name": pose_name,
        "angles": angles,
        "feedback": feedback,
        "scoring": scoring,
    }


# ----------------------------------------------------------------- auth UI

def auth_page() -> None:
    st.markdown(
        f"<h1 style='text-align:center'>🧘 Yoga <span style='color:{PRIMARY}'>AI</span></h1>"
        "<p style='text-align:center;color:#888'>Your Personal Yoga Coach — now on the web</p>",
        unsafe_allow_html=True,
    )
    _, mid, _ = st.columns([1, 1.2, 1])
    with mid:
        tab_login, tab_signup, tab_reset = st.tabs(
            ["Sign In", "Create Account", "Reset Password"]
        )

        with tab_login:
            email = st.text_input("Email", key="login_email")
            password = st.text_input("Password", type="password", key="login_pw")
            if st.button("Sign In", type="primary", use_container_width=True):
                if not email or not password:
                    st.warning("Please fill out all fields.")
                elif not validate_email(email):
                    st.error("Please enter a valid email address.")
                else:
                    try:
                        user = authenticate(email, password)
                    except AccountLockedError as exc:
                        st.error(
                            f"Too many failed attempts. Try again in {exc.seconds_left}s."
                        )
                        return
                    if user:
                        st.session_state.user = user
                        st.rerun()
                    else:
                        st.error("Invalid email or password.")

        with tab_signup:
            name = st.text_input("Full Name", key="su_name")
            s_email = st.text_input("Email", key="su_email")
            s_pw = st.text_input("Password", type="password", key="su_pw")
            s_confirm = st.text_input("Confirm Password", type="password", key="su_confirm")
            if st.button("Create Account", type="primary", use_container_width=True):
                if not all([name, s_email, s_pw, s_confirm]):
                    st.warning("Please fill out every field.")
                elif not validate_email(s_email):
                    st.error("Please enter a valid email address.")
                elif s_pw != s_confirm:
                    st.error("Passwords do not match.")
                elif email_exists(s_email):
                    st.error("This email is already registered.")
                else:
                    ok, msg = validate_password_strength(s_pw)
                    if not ok:
                        st.warning(msg)
                    else:
                        register_user(name, s_email, s_pw)
                        st.success("Account created! Sign in from the first tab.")

        with tab_reset:
            r_email = st.text_input("Registered Email", key="rp_email")
            r_pw = st.text_input("New Password", type="password", key="rp_pw")
            r_confirm = st.text_input("Confirm New Password", type="password", key="rp_confirm")
            if st.button("Reset Password", type="primary", use_container_width=True):
                if not all([r_email, r_pw, r_confirm]):
                    st.warning("Please fill out every field.")
                elif not email_exists(r_email):
                    st.error("No account is registered with this email.")
                elif r_pw != r_confirm:
                    st.error("Passwords do not match.")
                else:
                    ok, msg = validate_password_strength(r_pw)
                    if not ok:
                        st.warning(msg)
                    elif reset_password(r_email, r_pw):
                        st.success("Password updated. Sign in with your new password.")
                    else:
                        st.error("Could not update your password.")


# ----------------------------------------------------------------- pages

def analyze_page(user: dict) -> None:
    st.header("Analyze Your Pose")
    eng = get_engines()

    pose_names = ["Auto-Detect"] + eng["library"].get_all_pose_names()
    selected_pose = st.selectbox("Target pose", pose_names)

    tab_upload, tab_camera = st.tabs(["📁 Upload Photo", "📷 Camera Snapshot"])
    image = None
    with tab_upload:
        uploaded = st.file_uploader(
            "Choose a yoga pose photo", type=["jpg", "jpeg", "png", "bmp", "webp"]
        )
        if uploaded is not None:
            image = uploaded
    with tab_camera:
        snap = st.camera_input("Take a snapshot of your pose")
        if snap is not None:
            image = snap

    if image is None:
        st.info("Upload a photo or take a camera snapshot to get instant feedback.")
        return

    pil = Image.open(image).convert("RGB")
    bgr = cv2.cvtColor(np.array(pil), cv2.COLOR_RGB2BGR)

    with st.spinner("Analyzing pose..."):
        result = analyze_image(bgr, selected_pose)

    if not result["ok"]:
        st.error(
            "Could not detect a pose. Make sure the full body is visible "
            "with good lighting, then try again."
        )
        return

    col_img, col_metrics = st.columns([3, 2])
    with col_img:
        st.image(
            cv2.cvtColor(result["annotated"], cv2.COLOR_BGR2RGB),
            caption=f"Detected: {result['pose_name']}",
            use_container_width=True,
        )
    with col_metrics:
        scoring = result["scoring"] or {}
        st.metric("Detected Pose", result["pose_name"])
        st.metric("Detection Confidence", f"{result['confidence'] * 100:.1f}%")
        rule = scoring.get("rule_based_score")
        if rule is not None:
            st.metric("Rule-Based Score", f"{rule:.1f}%")
        pred = scoring.get("predicted_score")
        if pred is not None:
            st.metric("Predicted Score", f"{pred:.1f}%")

        st.subheader("Feedback")
        if result["feedback"]:
            for msg in result["feedback"]:
                st.warning(msg)
        else:
            st.success("Great form! No corrections needed.")

    if result["pose_name"] != "Unknown":
        get_engines()["store"].log_session(
            pose_name=result["pose_name"],
            accuracy_score=(scoring.get("rule_based_score") or result["confidence"] * 100),
            hold_time=0.0,
            session_duration=0.0,
            user_email=user.get("email"),
        )


def library_page() -> None:
    st.header("Pose Library")
    eng = get_engines()
    library = eng["library"]

    levels = library.get_difficulty_levels()
    difficulty = st.selectbox("Difficulty", levels)
    poses = library.filter_by_difficulty(difficulty)
    if not poses:
        st.info("No poses found for this difficulty.")
        return

    names = [p.get("name", "Unnamed") for p in poses]
    chosen = st.selectbox("Pose", names)
    pose = next((p for p in poses if p.get("name") == chosen), None)
    if not pose:
        return

    st.subheader(pose.get("name", ""))
    st.caption(f"Difficulty: {pose.get('difficulty', 'N/A')}")
    st.write(pose.get("description", "No description available."))

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("**Benefits**")
        for item in pose.get("benefits", []) or ["Not available"]:
            st.markdown(f"- {item}")
        st.markdown("**Ideal Joint Angles**")
        for joint, val in (pose.get("ideal_angles") or {}).items():
            st.markdown(f"- {joint}: {val}")
    with col2:
        st.markdown("**Common Mistakes**")
        for item in pose.get("common_mistakes", []) or ["Not available"]:
            st.markdown(f"- {item}")
        st.markdown("**Variations**")
        for item in pose.get("variations", []) or ["Not available"]:
            st.markdown(f"- {item}")


def plan_page(user: dict) -> None:
    st.header("My Plan")
    st.caption("Tell us why you're doing yoga and get a personalized plan.")

    profile = get_user_profile(user.get("email", ""))

    col_form, col_plan = st.columns([1, 2])
    with col_form:
        goal = st.selectbox(
            "Why are you doing yoga?", GOALS,
            index=GOALS.index(profile["goal"]) if profile.get("goal") in GOALS else 0,
        )
        level = st.radio(
            "Your experience level", LEVELS, horizontal=True,
            index=LEVELS.index(profile["level"]) if profile.get("level") in LEVELS else 0,
        )
        minutes = st.radio(
            "Minutes per day", MINUTES_OPTIONS, horizontal=True,
            index=MINUTES_OPTIONS.index(profile["minutes"])
            if profile.get("minutes") in MINUTES_OPTIONS else 1,
        )
        create = st.button("Create My Plan", type="primary", use_container_width=True)

    show_plan = create or bool(profile.get("goal"))
    if create:
        save_user_profile(
            user.get("email", ""), {"goal": goal, "level": level, "minutes": minutes}
        )
        st.toast("Plan saved to your profile!")

    with col_plan:
        if show_plan:
            plan = build_plan(goal, level, minutes)
            st.code(format_plan_text(plan), language=None)
        else:
            st.info("Answer the questions on the left and press 'Create My Plan'.")


def dashboard_page(user: dict) -> None:
    st.header("Your Progress")
    store = get_engines()["store"]
    email = user.get("email")

    stats = store.get_dashboard_stats(email)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Sessions", stats.get("total_sessions", 0))
    c2.metric("Avg Accuracy", f"{stats.get('avg_accuracy', 0):.1f}%")
    c3.metric("Best Hold", f"{stats.get('best_hold', 0):.1f}s")
    c4.metric("Best Pose", stats.get("best_pose", "N/A"))

    trend = store.get_accuracy_trend(limit=14, user_email=email)
    if trend:
        st.subheader("Accuracy Trend (last 14 days)")
        st.bar_chart(
            {row["day"]: row["avg_accuracy"] for row in trend},
            y_label="Avg accuracy (%)",
        )
    else:
        st.info("No sessions yet — analyze a pose to start tracking progress.")


# ----------------------------------------------------------------- main

def main() -> None:
    if "user" not in st.session_state:
        auth_page()
        return

    user = st.session_state.user
    with st.sidebar:
        st.markdown(f"### 🧘 Yoga AI")
        st.caption(f"Signed in as **{user.get('name', 'User')}**")
        if user.get("role") == "admin":
            st.caption("Role: 🛡️ ADMIN")
        has_profile = bool(get_user_profile(user.get("email", "")).get("goal"))
        pages = ["My Plan", "Analyze Pose", "Pose Library", "Dashboard"]
        page = st.radio("Navigate", pages, index=0 if not has_profile else 1)
        st.divider()
        if st.button("Log Out", use_container_width=True):
            del st.session_state.user
            st.rerun()

    if page == "My Plan":
        plan_page(user)
    elif page == "Analyze Pose":
        analyze_page(user)
    elif page == "Pose Library":
        library_page()
    else:
        dashboard_page(user)


main()
