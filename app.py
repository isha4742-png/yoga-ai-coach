"""
Yoga AI Pose Detection and Correction Application
Main Tkinter GUI application with image upload
and webcam streaming capabilities. Integrates pose detection, angle calculation,
and feedback generation for yoga poses. Provides a user-friendly interface for users to interact with the application.
Features:
- Image Upload: Users can upload photos of themselves performing yoga poses for analysis.
- Webcam Streaming: Real-time pose detection and feedback using the webcam.
- Pose Recognition: Automatically identifies the yoga pose being performed.
- Angle Calculation: Computes joint angles for key body parts to assess the pose accuracy.
- Feedback Generation: Provides actionable feedback to help users improve their poses.
- User Authentication: Simple sign-in/sign-up system to manage user accounts.
"""

# Importing Libraries
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import cv2
import numpy as np
from PIL import Image, ImageTk
import io
import os
import threading
import time
from typing import Dict, Optional

from pose_detector import PoseDetector
from angle_utils import calculate_all_angles
from feedback_engine import FeedbackEngine, recognize_pose
from skeleton_drawer import SkeletonDrawer
from pose_library import PoseLibrary
from progress_store import ProgressStore
from audio_feedback import AudioFeedbackService
from calibration import CalibrationSystem
from safety_monitor import SafetyMonitor
from comparison_engine import ComparisonEngine
from session_store import SessionStore
from session_recorder import SessionRecorder
from replay_engine import ReplayEngine
from coach_engine import CoachEngine
from analytics_engine import AnalyticsEngine
from analytics_controller import AnalyticsController
from scoring_engine import ScoringEngine
from heatmap_engine import HeatmapEngine
from session_analysis_controller import SessionAnalysisController
from recommendation_engine import RecommendationEngine
from voice_ai.conversation_manager import ConversationManager, VoiceCoachSession


class YogaAIApp:
    def __init__(
        self, root, on_logout=None, ui_adapter=None, user_email=None, user_role="user"
    ):
        """Initialize the main application"""
        self.root = root
        self.on_logout = on_logout
        self.ui_adapter = ui_adapter
        self.user_email = user_email
        self.user_role = user_role or "user"
        if self.ui_adapter is None:
            self.root.title("Yoga AI - Pose Detection & Correction")
            self.root.geometry("1200x900")
            self.root.configure(bg='#2c3e50')
            self.root.minsize(1000, 700)

        # Initialize components
        # Two detectors: streaming for webcam, static for photo uploads
        self.pose_detector_stream = PoseDetector(
            smoothing_window=5, static_image_mode=False
        )
        self.pose_detector_static = PoseDetector(
            smoothing_window=5, static_image_mode=True
        )
        self.feedback_engine = FeedbackEngine()
        self.skeleton_drawer = SkeletonDrawer()
        self.pose_library = PoseLibrary()
        self.progress_store = ProgressStore()
        self.audio_feedback = AudioFeedbackService()
        self.calibration_system = CalibrationSystem()
        self.safety_monitor = SafetyMonitor()
        self.comparison_engine = ComparisonEngine()
        self.session_store = SessionStore()
        self.session_recorder = SessionRecorder(self.session_store)
        self.replay_engine = ReplayEngine(self.session_store, self.skeleton_drawer)
        self.coach_engine = CoachEngine(self.progress_store, self.session_store)
        self.analytics_engine = AnalyticsEngine(self.progress_store, self.session_store)
        self.analytics_controller = AnalyticsController(self.root, self.analytics_engine)
        self.scoring_engine = ScoringEngine(
            auto_train=True,
            progress_store=self.progress_store,
        )
        self.heatmap_engine = HeatmapEngine()
        self.session_analysis_controller = SessionAnalysisController(
            self.root, self.session_store
        )
        self.recommendation_engine = RecommendationEngine(
            self.progress_store, self.session_store
        )
        self.voice_conversation = ConversationManager(
            self.coach_engine,
            recommendation_engine=self.recommendation_engine,
            user_email=self.user_email,
        )
        self.voice_coach_session = VoiceCoachSession(
            self.voice_conversation,
            on_status=self._on_voice_coach_status,
            on_turn_complete=self._on_voice_coach_turn,
        )
        self.last_scoring = {}
        self.pose_library_window = None
        self.dashboard_window = None
        self.coach_window = None
        self.comparison_window = None
        self.session_history_window = None
        self.session_replay_window = None
        self.last_processed_frame = None

        # Webcam state
        # We will initialize the webcam capture object when starting the webcam to avoid issues on some systems where it may not be available at startup
        self.cap = None
        self.is_camera_running = False
        self.webcam_job = None
        self.webcam_failures = 0
        self.webcam_session_started_at = None

        # Image tracking
        self.current_image = None
        self.current_image_path = None
        self._analyze_running = False
        self._shutting_down = False
        self._closing = False

        # Pose tracking
        self.current_pose = "Unknown"
        self.current_angles = {}
        self.current_landmarks = {}
        self.confidence = 0.0
        self.hold_threshold = 0.70
        self.target_hold_time = 15.0
        self.best_hold_time = 0.0
        self.current_hold_time = 0.0
        self.hold_start_time = None
        self.last_hold_pose = None
        self.hold_rewarded = False
        self.last_calibration_message = "Calibration pending."
        self.last_spoken_feedback = ""

        # Guided session state
        self.guided_mode_active = False
        self.guided_flow = ["Mountain Pose", "Tree Pose", "Warrior II", "Downward Dog"]
        self.guided_step_idx = 0
        self.guided_transition_until = None
        self.guided_session_started_at = None
        self.guided_completed = []

        # Setup legacy Tk UI only when no modern adapter is attached
        if self.ui_adapter is None:
            self.setup_ui()
            self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        else:
            self._init_modern_ui_refs()

    def _init_modern_ui_refs(self) -> None:
        """Placeholder attrs for code paths that reference legacy widgets."""
        self.confidence_label = None
        self.detected_pose_label = None
        self.rule_score_label = None
        self.predicted_score_label = None
        self.model_confidence_label = None
        self.current_stability_label = None
        self.avg_stability_label = None
        self.stability_trend_label = None
        self.current_hold_label = None
        self.best_hold_label = None
        self.target_hold_label = None
        self.hold_progress = None
        self.angles_text = None
        self.feedback_text = None
        self.webcam_button = None
        self.upload_button = None
        self.analyze_button = None
        self.clear_button = None
        self.webcam_status = None
        self.calibration_status_label = None
        self.image_label = None
        self.guided_status_label = self.ui_adapter.shell.widgets.get("guided_status_label")
        self.guided_button = self.ui_adapter.shell.widgets.get("guided_btn")
        self.pose_var = self.ui_adapter.shell.widgets.get("pose_var")
        self.audio_enabled_var = self.ui_adapter.shell.widgets.get("audio_enabled_var")
        self.audio_volume_scale = self.ui_adapter.shell.widgets.get("audio_volume")
        self.audio_frequency_scale = self.ui_adapter.shell.widgets.get("audio_freq")
    
    def setup_ui(self):
        """Setup the user interface"""
        # Main container
        main_frame = tk.Frame(self.root, bg='#2c3e50')
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Left panel - Image display and overlay
        left_panel = tk.Frame(main_frame, bg='#34495e', relief=tk.RAISED, bd=2)
        left_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))
        
        # Image label
        image_label = tk.Label(left_panel, text="Upload Your Yoga Pose Photo", 
                               bg='#34495e', fg='white', 
                               font=('Arial', 14, 'bold'))
        image_label.pack(pady=10)
        
        # Control buttons - Put them at the TOP for visibility
        button_frame = tk.Frame(left_panel, bg='#34495e')
        button_frame.pack(pady=15, padx=10, fill=tk.X)

        self.webcam_button = tk.Button(
            button_frame,
            text="🎥 Start Webcam",
            command=self.toggle_webcam,
            bg="#8e44ad",
            fg="white",
            font=("Arial", 14, "bold"),
            width=18,
            height=2,
            cursor="hand2",
        )
        self.webcam_button.pack(side=tk.LEFT, padx=5, expand=True, fill=tk.X)

        self.upload_button = tk.Button(button_frame, text="📷 Upload Photo", 
                                      command=self.upload_image,
                                      bg='#3498db', fg='white',
                                      font=('Arial', 14, 'bold'),
                                      width=18, height=2,
                                      cursor='hand2')
        self.upload_button.pack(side=tk.LEFT, padx=5, expand=True, fill=tk.X)
        
        self.analyze_button = tk.Button(button_frame, text="🔍 Analyze Pose", 
                                       command=self.analyze_pose,
                                       bg='#27ae60', fg='white',
                                       font=('Arial', 14, 'bold'),
                                       width=18, height=2,
                                       state=tk.DISABLED,
                                       cursor='hand2')
        self.analyze_button.pack(side=tk.LEFT, padx=5, expand=True, fill=tk.X)
        
        self.clear_button = tk.Button(button_frame, text="🗑️ Clear", 
                                     command=self.clear_image,
                                     bg='#e74c3c', fg='white',
                                     font=('Arial', 14, 'bold'),
                                     width=12, height=2,
                                     state=tk.DISABLED,
                                     cursor='hand2')
        self.clear_button.pack(side=tk.LEFT, padx=5, expand=True, fill=tk.X)

        self.webcam_status = tk.Label(
            left_panel,
            text="Webcam idle",
            bg="#34495e",
            fg="#bdc3c7",
            font=("Arial", 11, "italic"),
        )
        self.webcam_status.pack(pady=(0, 10))

        self.calibration_status_label = tk.Label(
            left_panel,
            text="Calibration: not started",
            bg="#34495e",
            fg="#95a5a6",
            font=("Arial", 10, "italic"),
        )
        self.calibration_status_label.pack(pady=(0, 10))
        
        # Image display
        self.image_label = tk.Label(left_panel, bg='#1a1a1a', 
                                   width=640, height=480,
                                   text="No image loaded\n\nClick '📷 Upload Photo' button above to begin",
                                   fg='white', font=('Arial', 12))
        self.image_label.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)
        
        # Right panel - Information and feedback
        right_panel = tk.Frame(main_frame, bg='#34495e', width=400,
                              relief=tk.RAISED, bd=2)
        right_panel.pack(side=tk.RIGHT, fill=tk.BOTH, padx=(10, 0))
        right_panel.pack_propagate(False)
        
        # Title
        title_label = tk.Label(right_panel, text="Yoga AI Assistant", 
                              bg='#34495e', fg='white',
                              font=('Arial', 16, 'bold'))
        title_label.pack(pady=15)
        
        # Detection confidence (MediaPipe visibility — rule-based path unchanged)
        confidence_frame = tk.Frame(right_panel, bg='#34495e')
        confidence_frame.pack(pady=10, padx=10, fill=tk.X)
        
        tk.Label(confidence_frame, text="Detection Confidence:", 
                bg='#34495e', fg='white', font=('Arial', 11)).pack(side=tk.LEFT)
        self.confidence_label = tk.Label(confidence_frame, text="0.0%", 
                                        bg='#34495e', fg='#f39c12',
                                        font=('Arial', 11, 'bold'))
        self.confidence_label.pack(side=tk.LEFT, padx=10)

        score_frame = tk.LabelFrame(
            right_panel,
            text="Pose Quality Scores",
            bg="#34495e",
            fg="white",
            font=("Arial", 11, "bold"),
        )
        score_frame.pack(pady=6, padx=10, fill=tk.X)

        self.rule_score_label = tk.Label(
            score_frame,
            text="Rule-Based Score: —",
            bg="#34495e",
            fg="#ecf0f1",
            font=("Arial", 10),
            anchor=tk.W,
        )
        self.rule_score_label.pack(fill=tk.X, padx=10, pady=(6, 2))

        self.predicted_score_label = tk.Label(
            score_frame,
            text="Predicted Score: —",
            bg="#34495e",
            fg="#1abc9c",
            font=("Arial", 10, "bold"),
            anchor=tk.W,
        )
        self.predicted_score_label.pack(fill=tk.X, padx=10, pady=2)

        self.model_confidence_label = tk.Label(
            score_frame,
            text="Model Confidence: —",
            bg="#34495e",
            fg="#3498db",
            font=("Arial", 10),
            anchor=tk.W,
        )
        self.model_confidence_label.pack(fill=tk.X, padx=10, pady=(2, 4))

        stability_frame = tk.LabelFrame(
            right_panel,
            text="Stability Analysis",
            bg="#34495e",
            fg="white",
            font=("Arial", 11, "bold"),
        )
        stability_frame.pack(pady=6, padx=10, fill=tk.X)

        self.current_stability_label = tk.Label(
            stability_frame,
            text="Current Stability: —",
            bg="#34495e",
            fg="#9b59b6",
            font=("Arial", 10, "bold"),
            anchor=tk.W,
        )
        self.current_stability_label.pack(fill=tk.X, padx=10, pady=(6, 2))

        self.avg_stability_label = tk.Label(
            stability_frame,
            text="Average Stability: —",
            bg="#34495e",
            fg="#ecf0f1",
            font=("Arial", 10),
            anchor=tk.W,
        )
        self.avg_stability_label.pack(fill=tk.X, padx=10, pady=2)

        self.stability_trend_label = tk.Label(
            stability_frame,
            text="Improvement Trend: —",
            bg="#34495e",
            fg="#bdc3c7",
            font=("Arial", 9),
            anchor=tk.W,
            wraplength=340,
            justify=tk.LEFT,
        )
        self.stability_trend_label.pack(fill=tk.X, padx=10, pady=(2, 8))

        hold_frame = tk.LabelFrame(
            right_panel,
            text="Hold Timer",
            bg="#34495e",
            fg="white",
            font=("Arial", 11, "bold"),
        )
        hold_frame.pack(pady=8, padx=10, fill=tk.X)

        self.current_hold_label = tk.Label(
            hold_frame,
            text="Current: 0.0s",
            bg="#34495e",
            fg="#ecf0f1",
            font=("Arial", 10),
        )
        self.current_hold_label.pack(anchor=tk.W, padx=10, pady=(6, 2))

        self.best_hold_label = tk.Label(
            hold_frame,
            text="Best: 0.0s",
            bg="#34495e",
            fg="#f1c40f",
            font=("Arial", 10, "bold"),
        )
        self.best_hold_label.pack(anchor=tk.W, padx=10, pady=2)

        self.target_hold_label = tk.Label(
            hold_frame,
            text=f"Target: {self.target_hold_time:.0f}s",
            bg="#34495e",
            fg="#2ecc71",
            font=("Arial", 10),
        )
        self.target_hold_label.pack(anchor=tk.W, padx=10, pady=(2, 8))

        audio_frame = tk.LabelFrame(
            right_panel,
            text="Audio Feedback",
            bg="#34495e",
            fg="white",
            font=("Arial", 11, "bold"),
        )
        audio_frame.pack(pady=8, padx=10, fill=tk.X)

        self.audio_enabled_var = tk.BooleanVar(value=False)
        self.audio_toggle = tk.Checkbutton(
            audio_frame,
            text="Enable Voice Guidance",
            variable=self.audio_enabled_var,
            command=self._on_audio_toggle,
            bg="#34495e",
            fg="white",
            activebackground="#34495e",
            activeforeground="white",
            selectcolor="#2c3e50",
        )
        self.audio_toggle.pack(anchor=tk.W, padx=8, pady=(5, 2))

        tk.Label(
            audio_frame, text="Volume", bg="#34495e", fg="#dfe6e9", font=("Arial", 10)
        ).pack(anchor=tk.W, padx=8)
        self.audio_volume_var = tk.DoubleVar(value=0.8)
        audio_volume = tk.Scale(
            audio_frame,
            from_=0.0,
            to=1.0,
            resolution=0.1,
            orient=tk.HORIZONTAL,
            bg="#34495e",
            fg="#dfe6e9",
            highlightthickness=0,
            variable=self.audio_volume_var,
            command=self._on_audio_volume_change,
        )
        audio_volume.pack(fill=tk.X, padx=8)

        tk.Label(
            audio_frame,
            text="Feedback Frequency (sec)",
            bg="#34495e",
            fg="#dfe6e9",
            font=("Arial", 10),
        ).pack(anchor=tk.W, padx=8)
        self.audio_frequency_var = tk.DoubleVar(value=3.0)
        audio_frequency = tk.Scale(
            audio_frame,
            from_=1.0,
            to=10.0,
            resolution=1.0,
            orient=tk.HORIZONTAL,
            bg="#34495e",
            fg="#dfe6e9",
            highlightthickness=0,
            variable=self.audio_frequency_var,
            command=self._on_audio_frequency_change,
        )
        audio_frequency.pack(fill=tk.X, padx=8, pady=(0, 6))
        
        # Pose selection
        pose_frame = tk.Frame(right_panel, bg='#34495e')
        pose_frame.pack(pady=10, padx=10, fill=tk.X)
        
        tk.Label(pose_frame, text="Select Pose:", 
                bg='#34495e', fg='white', font=('Arial', 11)).pack(anchor=tk.W)
        
        self.pose_var = tk.StringVar(value="Auto-Detect")
        pose_combo = ttk.Combobox(pose_frame, textvariable=self.pose_var,
                                 values=["Auto-Detect"] + self.pose_library.get_all_pose_names(),
                                 state='readonly', width=25)
        pose_combo.pack(pady=5, fill=tk.X)
        pose_combo.bind('<<ComboboxSelected>>', self.on_pose_selected)

        self.pose_library_button = tk.Button(
            pose_frame,
            text="📚 Browse Pose Library",
            command=self.open_pose_library,
            bg="#16a085",
            fg="white",
            font=("Arial", 10, "bold"),
            cursor="hand2",
        )
        self.pose_library_button.pack(pady=(3, 0), fill=tk.X)

        self.dashboard_button = tk.Button(
            pose_frame,
            text="📈 Open Progress Dashboard",
            command=self.open_progress_dashboard,
            bg="#2980b9",
            fg="white",
            font=("Arial", 10, "bold"),
            cursor="hand2",
        )
        self.dashboard_button.pack(pady=(3, 0), fill=tk.X)

        self.analytics_button = tk.Button(
            pose_frame,
            text="📊 Analytics Dashboard",
            command=self.open_analytics_dashboard,
            bg="#8e44ad",
            fg="white",
            font=("Arial", 10, "bold"),
            cursor="hand2",
        )
        self.analytics_button.pack(pady=(3, 0), fill=tk.X)

        self.guided_button = tk.Button(
            pose_frame,
            text="🧘 Start Guided Session",
            command=self.toggle_guided_session,
            bg="#9b59b6",
            fg="white",
            font=("Arial", 10, "bold"),
            cursor="hand2",
        )
        self.guided_button.pack(pady=(3, 0), fill=tk.X)

        self.guided_status_label = tk.Label(
            pose_frame,
            text="Guided Mode: Off",
            bg="#34495e",
            fg="#bdc3c7",
            font=("Arial", 9, "italic"),
            wraplength=260,
            justify=tk.LEFT,
            anchor=tk.W,
        )
        self.guided_status_label.pack(fill=tk.X, pady=(4, 0))

        self.compare_button = tk.Button(
            pose_frame,
            text="⚖ Compare with Reference",
            command=self.open_pose_comparison,
            bg="#d35400",
            fg="white",
            font=("Arial", 10, "bold"),
            cursor="hand2",
        )
        self.compare_button.pack(pady=(3, 0), fill=tk.X)

        self.session_history_button = tk.Button(
            pose_frame,
            text="🕘 Session History",
            command=self.open_session_history,
            bg="#7f8c8d",
            fg="white",
            font=("Arial", 10, "bold"),
            cursor="hand2",
        )
        self.session_history_button.pack(pady=(3, 0), fill=tk.X)

        self.coach_button = tk.Button(
            pose_frame,
            text="🧠 AI Yoga Coach",
            command=self.open_coach_dashboard,
            bg="#1abc9c",
            fg="white",
            font=("Arial", 10, "bold"),
            cursor="hand2",
        )
        self.coach_button.pack(pady=(3, 0), fill=tk.X)
        
        # Detected pose
        detected_frame = tk.Frame(right_panel, bg='#34495e')
        detected_frame.pack(pady=10, padx=10, fill=tk.X)
        
        tk.Label(detected_frame, text="Detected Pose:", 
                bg='#34495e', fg='white', font=('Arial', 11)).pack(anchor=tk.W)
        self.detected_pose_label = tk.Label(detected_frame, text="Unknown", 
                                           bg='#34495e', fg='#3498db',
                                           font=('Arial', 12, 'bold'))
        self.detected_pose_label.pack(pady=5, anchor=tk.W)
        
        # Angles display
        angles_frame = tk.LabelFrame(right_panel, text="Joint Angles", 
                                    bg='#34495e', fg='white',
                                    font=('Arial', 11, 'bold'))
        angles_frame.pack(pady=10, padx=10, fill=tk.BOTH, expand=True)
        
        self.angles_text = tk.Text(angles_frame, bg='#2c3e50', fg='#ecf0f1',
                                  font=('Courier', 10), height=8,
                                  wrap=tk.WORD, state=tk.DISABLED)
        self.angles_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Feedback panel
        feedback_frame = tk.LabelFrame(right_panel, text="Correction Feedback", 
                                       bg='#34495e', fg='white',
                                       font=('Arial', 11, 'bold'))
        feedback_frame.pack(pady=10, padx=10, fill=tk.BOTH, expand=True)
        
        # Scrollbar for feedback
        feedback_scroll = tk.Scrollbar(feedback_frame)
        feedback_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.feedback_text = tk.Text(feedback_frame, bg='#2c3e50', fg='#e74c3c',
                                     font=('Arial', 11), height=6,
                                     wrap=tk.WORD, state=tk.DISABLED,
                                     yscrollcommand=feedback_scroll.set)
        self.feedback_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        feedback_scroll.config(command=self.feedback_text.yview)
    
    @staticmethod
    def _load_image_from_path(file_path: str) -> Optional[np.ndarray]:
        """Load an image as a BGR array (unicode paths, PIL fallback)."""
        if not file_path or not os.path.isfile(file_path):
            return None

        try:
            with open(file_path, "rb") as img_file:
                data = img_file.read()
        except OSError:
            return None

        if not data:
            return None

        buffer = np.frombuffer(data, dtype=np.uint8)
        image = cv2.imdecode(buffer, cv2.IMREAD_COLOR)
        if image is not None:
            return image

        try:
            pil_image = Image.open(io.BytesIO(data))
            pil_image.load()
            if pil_image.mode != "RGB":
                pil_image = pil_image.convert("RGB")
            rgb = np.asarray(pil_image)
            return cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
        except Exception:
            return None

    def upload_image(self):
        """Upload and display an image"""
        if self.is_camera_running:
            self.stop_webcam()

        file_path = filedialog.askopenfilename(
            title="Select a Yoga Pose Image",
            filetypes=[
                ("Image files", "*.jpg *.jpeg *.png *.bmp *.gif *.webp"),
                ("JPEG files", "*.jpg *.jpeg"),
                ("PNG files", "*.png"),
                ("All files", "*.*")
            ]
        )
        
        if not file_path:
            return
        
        image = self._load_image_from_path(file_path)
        if image is None:
            messagebox.showerror(
                "Error",
                "Could not load this image.\n\n"
                "Try a JPG or PNG file that is fully downloaded "
                "(not a cloud-only placeholder) and under 20 MB.",
            )
            return

        try:
            self.current_image = image
            self.current_image_path = file_path
            
            try:
                self.display_image(image)
            except Exception as exc:
                messagebox.showerror("Error", f"Failed to display image: {exc}")
                return

            if self.ui_adapter:
                self.ui_adapter.set_analyze_enabled(True)
                self.ui_adapter.set_clear_enabled(True)
            else:
                self.analyze_button.config(state=tk.NORMAL)
                self.clear_button.config(state=tk.NORMAL)

            self.current_pose = "Unknown"
            self.current_angles = {}
            self.current_landmarks = {}
            self.confidence = 0.0
            self.last_scoring = {}
            self._set_detected_pose("Unknown")
            self._reset_score_labels()
            self._reset_hold_tracking()
            self.update_ui(0.0, {}, [])

            if self.ui_adapter:
                self.ui_adapter.set_webcam_status("Analyzing image...", "warn")

            self.root.after(50, self.analyze_pose)

        except Exception as e:
            messagebox.showerror("Error", f"Failed to process image: {str(e)}")
    
    def display_image(self, image):
        """Display image in the label"""
        if self.ui_adapter:
            self.ui_adapter.set_preview_image(image)
            return
        try:
            # Resize image to fit the label if needed
            height, width = image.shape[:2]
            max_width, max_height = 640, 480
            
            if width > max_width or height > max_height:
                scale = min(max_width / width, max_height / height)
                new_width = int(width * scale)
                new_height = int(height * scale)
                image_resized = cv2.resize(image, (new_width, new_height))
            else:
                image_resized = image
            
            # Convert BGR to RGB for display
            image_rgb = cv2.cvtColor(image_resized, cv2.COLOR_BGR2RGB)
            image_pil = Image.fromarray(image_rgb)
            image_tk = ImageTk.PhotoImage(image=image_pil)
            
            self.image_label.config(image=image_tk, text="")
            self.image_label.image = image_tk  # Keep a reference
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to display image: {str(e)}")
    
    def analyze_pose(self):
        """Analyze the uploaded image for pose detection (non-blocking)."""
        if self._shutting_down:
            return
        if self.current_image is None:
            messagebox.showwarning("Warning", "Please upload an image first.")
            return
        if self._analyze_running:
            return

        self._analyze_running = True
        if self.ui_adapter:
            self.ui_adapter.set_analyze_busy(True)
            self.ui_adapter.set_webcam_status("Analyzing image...", "warn")
        elif hasattr(self, "analyze_button"):
            self.analyze_button.config(state=tk.DISABLED)

        frame_copy = self.current_image.copy()
        selected_pose = self._get_selected_pose()

        def worker():
            try:
                result = self._run_pose_analysis(frame_copy, selected_pose)
            except Exception as exc:
                result = {"ok": False, "error": str(exc)}
            self.root.after(0, lambda r=result: self._finish_analyze(r))

        threading.Thread(target=worker, daemon=True).start()

    def _run_pose_analysis(self, frame, selected_pose: str) -> Dict:
        """CPU-heavy pose pipeline — must not touch Tk widgets."""
        h, w = frame.shape[:2]
        min_side = min(h, w)
        if min_side < 480:
            scale = 480 / min_side
            new_w, new_h = int(w * scale), int(h * scale)
            frame = cv2.resize(frame, (new_w, new_h))

        landmarks, confidence, _mp_landmarks = self.pose_detector_static.detect(frame)
        if not landmarks:
            return {"ok": False, "no_pose": True}

        calculated_angles = calculate_all_angles(landmarks) or {}
        angles = dict(calculated_angles)
        for joint in ("knee", "elbow", "shoulder", "hip"):
            if angles.get(joint) is None:
                angles[joint] = {}

        if selected_pose == "Auto-Detect":
            pose_name = recognize_pose(angles, landmarks)
        else:
            pose_name = selected_pose

        annotated = self.skeleton_drawer.draw_skeleton(frame, landmarks)
        annotated = self.skeleton_drawer.draw_angles(annotated, angles, landmarks)

        feedback_messages = self.feedback_engine.analyze_pose(
            landmarks, angles, pose_name
        )
        safety_events = self.safety_monitor.evaluate(angles)
        for event in safety_events:
            feedback_messages.append(event["message"])

        self.scoring_engine.set_static_mode(True)
        scoring = self.scoring_engine.evaluate(
            landmarks,
            angles,
            pose_name,
            detection_confidence=confidence,
        )
        self.scoring_engine.set_static_mode(False)

        annotated = self.skeleton_drawer.draw_confidence(annotated, confidence)
        annotated = self.skeleton_drawer.draw_pose_name(annotated, pose_name)

        return {
            "ok": True,
            "landmarks": landmarks,
            "confidence": confidence,
            "angles": angles,
            "pose_name": pose_name,
            "feedback_messages": feedback_messages,
            "safety_events": safety_events,
            "scoring": scoring,
            "frame": annotated,
        }

    def _finish_analyze(self, result: Dict) -> None:
        """Apply analysis results on the main UI thread."""
        self._analyze_running = False
        if self._shutting_down:
            return
        if self.ui_adapter:
            self.ui_adapter.set_analyze_busy(False)
            self.ui_adapter.set_webcam_status("Photo ready", "idle")
        elif hasattr(self, "analyze_button"):
            self.analyze_button.config(state=tk.NORMAL)

        if not result.get("ok"):
            if result.get("no_pose"):
                messagebox.showinfo(
                    "No Pose Detected",
                    "Could not detect a pose in the image.\n\n"
                    "Please ensure:\n"
                    "• The person is clearly visible\n"
                    "• The image shows a full body view\n"
                    "• There is good lighting\n"
                    "• Try a higher-resolution image if available",
                )
            elif result.get("error"):
                messagebox.showerror("Error", f"Failed to analyze pose: {result['error']}")
            return

        landmarks = result["landmarks"]
        confidence = result["confidence"]
        angles = result["angles"]
        pose_name = result["pose_name"]
        feedback_messages = result["feedback_messages"]
        scoring = result["scoring"]
        frame = result["frame"]

        self.confidence = confidence
        self.current_landmarks = landmarks
        self.current_angles = angles
        self.current_pose = pose_name
        self._set_detected_pose(pose_name)
        self.last_scoring = scoring

        for event in result.get("safety_events", []):
            self.progress_store.log_safety_event(
                event_type=event["event_type"],
                pose_name=pose_name,
                severity=event["severity"],
                details=event["message"],
            )

        if feedback_messages:
            self.audio_feedback.speak(feedback_messages[0])

        self.session_recorder.start("image", user_email=self.user_email)
        self.session_recorder.record_snapshot(
            pose_name=pose_name,
            accuracy_score=confidence,
            landmarks=landmarks,
            feedback_messages=feedback_messages,
            force=True,
        )
        self.session_recorder.stop()

        self.last_processed_frame = frame.copy()
        self.display_image(frame)
        self.update_ui(confidence, angles, feedback_messages, scoring)
        self._reset_hold_tracking()

        if pose_name != "Unknown":
            self.progress_store.log_session(
                pose_name=pose_name,
                accuracy_score=scoring.get("rule_based_score", confidence * 100),
                hold_time=0.0,
                session_duration=0.0,
                user_email=self.user_email,
            )
    
    def clear_image(self):
        """Clear the current image and reset"""
        if self.is_camera_running:
            self.stop_webcam()
        self.current_image = None
        self.current_image_path = None
        self.current_pose = "Unknown"
        self.current_angles = {}
        self.current_landmarks = {}
        self.confidence = 0.0
        self.last_scoring = {}
        
        if self.ui_adapter:
            self.ui_adapter.clear_preview()
            self.ui_adapter.set_analyze_enabled(False)
            self.ui_adapter.set_clear_enabled(False)
        else:
            self.image_label.config(image='',
                                   text="No image loaded\nClick 'Upload Photo' to begin")
            self.image_label.image = None
            self.analyze_button.config(state=tk.DISABLED)
            self.clear_button.config(state=tk.DISABLED)

        self._set_detected_pose("Unknown")
        self._reset_hold_tracking()
        self._reset_score_labels()
        self.update_ui(0.0, {}, [])
    
    def on_pose_selected(self, event=None):
        """Handle pose selection change"""
        selected = (
            self.ui_adapter.get_pose_selection()
            if self.ui_adapter
            else self.pose_var.get()
        )
        if selected != "Auto-Detect":
            self.current_pose = selected
            self._set_detected_pose(selected)
            
            # Re-analyze if image is loaded
            if self.current_image is not None:
                self.analyze_pose()

    def _on_audio_toggle(self):
        """Enable or disable audio guidance."""
        self.audio_feedback.set_enabled(self.audio_enabled_var.get())

    def _on_audio_volume_change(self, value):
        """Handle volume slider updates."""
        vol = float(value) / 100.0 if float(value) > 1.0 else float(value)
        self.audio_feedback.set_volume(vol)
        if hasattr(self, "voice_conversation"):
            self.voice_conversation.tts.set_volume(vol)

    def _on_audio_frequency_change(self, value):
        """Handle speech frequency slider updates."""
        self.audio_feedback.set_frequency(float(value))

    def _set_detected_pose(self, text: str) -> None:
        """Update detected pose label (legacy Tk or CustomTkinter)."""
        if self.ui_adapter:
            lbl = self.ui_adapter.shell.widgets.get("detected_pose_label")
            if lbl:
                lbl.configure(text=f"Detected Pose: {text}")
        elif self.detected_pose_label:
            self.detected_pose_label.config(text=text)

    def _get_selected_pose(self) -> str:
        if self.ui_adapter:
            return self.ui_adapter.get_pose_selection()
        return self.pose_var.get()

    def open_pose_comparison(self):
        """Open side-by-side reference vs user pose comparison view."""
        landmarks, frame, pose_name = self._resolve_comparison_inputs()
        if not landmarks or frame is None:
            messagebox.showwarning(
                "Pose Comparison",
                "No pose data available.\n\n"
                "Upload/analyze an image or start webcam with a visible pose first.",
            )
            return

        if pose_name == "Unknown" or pose_name == "Auto-Detect":
            messagebox.showwarning(
                "Pose Comparison",
                "Select a specific pose (not Auto-Detect) or analyze until a pose is recognized.",
            )
            return

        if not self.comparison_engine.has_reference(pose_name):
            available = ", ".join(self.comparison_engine.get_available_poses())
            messagebox.showerror(
                "Pose Comparison",
                f"No reference template for '{pose_name}'.\n\nAvailable: {available}",
            )
            return

        h, w = frame.shape[:2]
        comparison = self.comparison_engine.compare(landmarks, pose_name, w, h)
        if not comparison.get("ok"):
            messagebox.showerror("Pose Comparison", comparison.get("error", "Comparison failed."))
            return

        side_by_side = self.comparison_engine.build_side_by_side(
            frame, landmarks, pose_name, comparison
        )
        report = self.comparison_engine.format_report(comparison)

        if self.comparison_window and self.comparison_window.winfo_exists():
            self.comparison_window.destroy()

        self.comparison_window = tk.Toplevel(self.root)
        self.comparison_window.title(f"Pose Comparison - {pose_name}")
        self.comparison_window.geometry("1100x620")
        self.comparison_window.configure(bg="#1f2a35")

        container = tk.Frame(self.comparison_window, bg="#1f2a35")
        container.pack(fill=tk.BOTH, expand=True, padx=12, pady=12)

        tk.Label(
            container,
            text="Reference Pose  |  Your Pose",
            bg="#1f2a35",
            fg="white",
            font=("Arial", 14, "bold"),
        ).pack(anchor=tk.W, pady=(0, 8))

        image_rgb = cv2.cvtColor(side_by_side, cv2.COLOR_BGR2RGB)
        image_pil = Image.fromarray(image_rgb)
        image_tk = ImageTk.PhotoImage(image=image_pil, master=self.root)
        image_label = tk.Label(container, image=image_tk, bg="#1f2a35")
        image_label.image = image_tk
        image_label.pack(fill=tk.BOTH, expand=True)

        report_frame = tk.LabelFrame(
            container,
            text="Comparison Details",
            bg="#2d3e50",
            fg="white",
            font=("Arial", 11, "bold"),
        )
        report_frame.pack(fill=tk.BOTH, expand=True, pady=(10, 0))

        report_text = tk.Text(
            report_frame,
            bg="#34495e",
            fg="#ecf0f1",
            font=("Consolas", 10),
            height=10,
            wrap=tk.WORD,
            state=tk.DISABLED,
        )
        report_text.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)
        report_text.config(state=tk.NORMAL)
        report_text.insert(tk.END, report)
        report_text.config(state=tk.DISABLED)

    def _resolve_comparison_inputs(self):
        """
        Resolve landmarks, frame, and pose name for comparison.

        Re-detects from uploaded image when landmarks are stale; uses latest
        webcam frame when streaming.
        """
        pose_name = self.current_pose
        selected = self._get_selected_pose()
        if selected != "Auto-Detect":
            pose_name = selected

        frame = self.last_processed_frame
        landmarks = self.current_landmarks

        if self.current_image is not None and (not landmarks or frame is None):
            frame = self.current_image.copy()
            h, w = frame.shape[:2]
            min_side = min(h, w)
            if min_side < 480:
                scale = 480 / min_side
                frame = cv2.resize(frame, (int(w * scale), int(h * scale)))
            landmarks, _, _ = self.pose_detector_static.detect(frame)
            if landmarks:
                self.current_landmarks = landmarks
                self.last_processed_frame = frame.copy()

        return landmarks, frame, pose_name

    def refresh_history(self) -> None:
        self._refresh_session_history_list()

    def open_session_history(self):
        """Open Session History page listing recorded sessions."""
        if self.ui_adapter:
            self.ui_adapter.navigate("history")
            self.refresh_history()
            return
        if self.session_history_window and self.session_history_window.winfo_exists():
            self._refresh_session_history_list()
            self.session_history_window.focus_force()
            return

        self.session_history_window = tk.Toplevel(self.root)
        self.session_history_window.title("Session History")
        self.session_history_window.geometry("900x520")
        self.session_history_window.configure(bg="#1f2a35")

        container = tk.Frame(self.session_history_window, bg="#1f2a35")
        container.pack(fill=tk.BOTH, expand=True, padx=12, pady=12)

        tk.Label(
            container,
            text="Recorded Yoga Sessions",
            bg="#1f2a35",
            fg="white",
            font=("Arial", 16, "bold"),
        ).pack(anchor=tk.W, pady=(0, 8))

        body = tk.Frame(container, bg="#1f2a35")
        body.pack(fill=tk.BOTH, expand=True)

        list_frame = tk.Frame(body, bg="#2d3e50")
        list_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))

        columns = ("id", "type", "started", "pose", "accuracy", "frames")
        self.session_tree = ttk.Treeview(
            list_frame, columns=columns, show="headings", height=18
        )
        for col, label, width in [
            ("id", "ID", 50),
            ("type", "Type", 70),
            ("started", "Started", 160),
            ("pose", "Pose", 120),
            ("accuracy", "Avg %", 70),
            ("frames", "Frames", 60),
        ]:
            self.session_tree.heading(col, text=label)
            self.session_tree.column(col, width=width, anchor=tk.W)
        self.session_tree.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)
        self.session_tree.bind("<<TreeviewSelect>>", self._on_session_history_select)

        detail_frame = tk.Frame(body, bg="#2d3e50")
        detail_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.session_detail_text = tk.Text(
            detail_frame,
            bg="#34495e",
            fg="#ecf0f1",
            font=("Consolas", 10),
            wrap=tk.WORD,
            state=tk.DISABLED,
        )
        self.session_detail_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        controls = tk.Frame(container, bg="#1f2a35")
        controls.pack(fill=tk.X, pady=(10, 0))

        tk.Button(
            controls,
            text="Refresh",
            command=self._refresh_session_history_list,
            bg="#2980b9",
            fg="white",
            font=("Arial", 10, "bold"),
        ).pack(side=tk.LEFT, padx=4)

        tk.Button(
            controls,
            text="Replay Selected",
            command=self.open_session_replay,
            bg="#27ae60",
            fg="white",
            font=("Arial", 10, "bold"),
        ).pack(side=tk.LEFT, padx=4)

        tk.Button(
            controls,
            text="Analyze Session",
            command=self.open_session_analysis,
            bg="#e67e22",
            fg="white",
            font=("Arial", 10, "bold"),
        ).pack(side=tk.LEFT, padx=4)

        self._refresh_session_history_list()

    def open_session_analysis(self):
        """Open body heatmap session analysis for the selected recording."""
        selection = (
            self.ui_adapter.get_history_tree()
            if self.ui_adapter
            else getattr(self, "session_tree", None)
        )
        if not selection or not selection.selection():
            messagebox.showwarning(
                "Session Analysis", "Select a session from history first."
            )
            return
        session_id = int(selection.selection()[0])
        if not self.session_store.get_frames(session_id):
            messagebox.showerror(
                "Session Analysis", "No frame data for this session."
            )
            return
        self.session_analysis_controller.open_analysis(session_id)

    def _refresh_session_history_list(self):
        tree = (
            self.ui_adapter.get_history_tree()
            if self.ui_adapter
            else getattr(self, "session_tree", None)
        )
        if not tree:
            return
        for item in tree.get_children():
            tree.delete(item)

        sessions = self.session_store.list_sessions(limit=100, user_email=self.user_email)
        for s in sessions:
            started = (s.get("started_at") or "")[:19].replace("T", " ")
            tree.insert(
                "",
                tk.END,
                iid=str(s["id"]),
                values=(
                    s["id"],
                    s.get("session_type", ""),
                    started,
                    s.get("primary_pose", "Unknown"),
                    f'{s.get("avg_accuracy", 0):.1f}',
                    s.get("frame_count", 0),
                ),
            )

        if self.ui_adapter:
            msg = (
                "Select a session, then use Replay or Analyze Heatmap."
                if sessions
                else "No recorded sessions yet.\n\nAnalyze an image or run webcam to record."
            )
            self.ui_adapter.update_history_detail(msg)
            return
        self.session_detail_text.config(state=tk.NORMAL)
        self.session_detail_text.delete(1.0, tk.END)
        if sessions:
            self.session_detail_text.insert(
                tk.END, "Select a session and click Replay Selected."
            )
        else:
            self.session_detail_text.insert(
                tk.END, "No recorded sessions yet.\n\nAnalyze an image or run webcam to record."
            )
        self.session_detail_text.config(state=tk.DISABLED)

    def on_session_history_select(self, event=None):
        """Public alias for CustomTkinter tree binding."""
        self._on_session_history_select(event)

    def _on_session_history_select(self, event=None):
        tree = (
            self.ui_adapter.get_history_tree()
            if self.ui_adapter
            else getattr(self, "session_tree", None)
        )
        if not tree:
            return
        selection = tree.selection()
        if not selection:
            return
        session_id = int(selection[0])
        session = self.session_store.get_session(session_id)
        if not session:
            return
        lines = [
            f"Session ID: {session['id']}",
            f"Type: {session.get('session_type')}",
            f"Started: {session.get('started_at')}",
            f"Ended: {session.get('ended_at') or 'N/A'}",
            f"Primary Pose: {session.get('primary_pose')}",
            f"Average Accuracy: {session.get('avg_accuracy', 0):.1f}%",
            f"Frame Count: {session.get('frame_count', 0)}",
            "",
            "Click 'Analyze Session' for full heatmap breakdown.",
        ]
        frames = self.session_store.get_frames(session_id)
        if frames:
            preview = self.heatmap_engine.analyze_session(
                frames, default_pose=session.get("primary_pose") or "Unknown",
            )
            lines.append("")
            lines.append("Region preview:")
            for row in preview.get("regions", []):
                lines.append(f"  {row['region']}: {row['score']:.1f}%")
            if preview.get("weakest_region"):
                lines.append(f"  Weakest: {preview['weakest_region']}")

        detail = "\n".join(lines)
        if self.ui_adapter:
            self.ui_adapter.update_history_detail(detail)
            return
        self.session_detail_text.config(state=tk.NORMAL)
        self.session_detail_text.delete(1.0, tk.END)
        self.session_detail_text.insert(tk.END, detail)
        self.session_detail_text.config(state=tk.DISABLED)

    def open_session_replay(self):
        """Open replay viewer with playback controls for selected session."""
        tree = (
            self.ui_adapter.get_history_tree()
            if self.ui_adapter
            else getattr(self, "session_tree", None)
        )
        if not tree or not tree.selection():
            messagebox.showwarning("Replay", "Select a session from history first.")
            return

        session_id = int(tree.selection()[0])
        if not self.replay_engine.load_session(session_id):
            messagebox.showerror("Replay", "Could not load session frames.")
            return

        if self.ui_adapter:
            self.ui_adapter.navigate("history")
            self._update_replay_view()
            return

        if self.session_replay_window and self.session_replay_window.winfo_exists():
            self.replay_engine.stop_playback()
            self.session_replay_window.destroy()

        self.session_replay_window = tk.Toplevel(self.root)
        self.session_replay_window.title(f"Session Replay #{session_id}")
        self.session_replay_window.geometry("760x640")
        self.session_replay_window.configure(bg="#1f2a35")
        self.session_replay_window.protocol(
            "WM_DELETE_WINDOW", self._close_session_replay_window
        )

        container = tk.Frame(self.session_replay_window, bg="#1f2a35")
        container.pack(fill=tk.BOTH, expand=True, padx=12, pady=12)

        self.replay_status_label = tk.Label(
            container,
            text=self.replay_engine.get_status_text(),
            bg="#1f2a35",
            fg="#bdc3c7",
            font=("Arial", 10),
            wraplength=700,
            justify=tk.LEFT,
        )
        self.replay_status_label.pack(anchor=tk.W, pady=(0, 8))

        self.replay_image_label = tk.Label(container, bg="#1a1a1a")
        self.replay_image_label.pack(fill=tk.BOTH, expand=True)

        feedback_frame = tk.LabelFrame(
            container,
            text="Recorded Feedback",
            bg="#2d3e50",
            fg="white",
            font=("Arial", 11, "bold"),
        )
        feedback_frame.pack(fill=tk.X, pady=(8, 0))

        self.replay_feedback_text = tk.Text(
            feedback_frame,
            bg="#34495e",
            fg="#e74c3c",
            height=5,
            font=("Arial", 10),
            wrap=tk.WORD,
            state=tk.DISABLED,
        )
        self.replay_feedback_text.pack(fill=tk.X, padx=8, pady=8)

        controls = tk.Frame(container, bg="#1f2a35")
        controls.pack(fill=tk.X, pady=(10, 0))

        tk.Button(
            controls, text="⏮ Back", command=self._replay_step_backward,
            bg="#34495e", fg="white", width=10,
        ).pack(side=tk.LEFT, padx=4)
        tk.Button(
            controls, text="▶ Play", command=self._replay_play,
            bg="#27ae60", fg="white", width=10,
        ).pack(side=tk.LEFT, padx=4)
        tk.Button(
            controls, text="⏸ Pause", command=self._replay_pause,
            bg="#f39c12", fg="white", width=10,
        ).pack(side=tk.LEFT, padx=4)
        tk.Button(
            controls, text="⏭ Forward", command=self._replay_step_forward,
            bg="#34495e", fg="white", width=10,
        ).pack(side=tk.LEFT, padx=4)

        self._update_replay_view()

    def _update_replay_view(self):
        if not self.ui_adapter and (
            not self.session_replay_window or not self.session_replay_window.winfo_exists()
        ):
            return
        frame = self.replay_engine.render_current_frame()
        frame_data = self.replay_engine.get_current_frame()
        if frame_data and frame_data.get("landmarks"):
            landmarks = self.replay_engine._scale_landmarks_to_canvas(
                frame_data["landmarks"], frame.shape[1], frame.shape[0]
            )
            angles = calculate_all_angles(landmarks) or {}
            for joint in ("knee", "elbow", "shoulder", "hip"):
                if angles.get(joint) is None:
                    angles[joint] = {}
            pose = frame_data.get("pose_name", "Unknown")
            report = self.heatmap_engine.compute_region_report(
                landmarks, angles, pose
            )
            frame = self.heatmap_engine.draw_heatmap_overlay(
                frame, landmarks, report
            )
        image_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        image_pil = Image.fromarray(image_rgb)
        image_tk = ImageTk.PhotoImage(image=image_pil)
        if self.ui_adapter:
            self.ui_adapter.set_replay_image(frame)
            self.ui_adapter.update_replay_feedback(self.replay_engine.get_current_feedback_text())
            idx = self.replay_engine.current_index + 1
            total = self.replay_engine.frame_count
            self.ui_adapter.update_replay_status(
                f"{self.replay_engine.get_status_text()} | Frame {idx}/{total}"
            )
            return

        self.replay_image_label.config(image=image_tk)
        self.replay_image_label.image = image_tk

        self.replay_feedback_text.config(state=tk.NORMAL)
        self.replay_feedback_text.delete(1.0, tk.END)
        self.replay_feedback_text.insert(tk.END, self.replay_engine.get_current_feedback_text())
        self.replay_feedback_text.config(state=tk.DISABLED)

        idx = self.replay_engine.current_index + 1
        total = self.replay_engine.frame_count
        self.replay_status_label.config(
            text=f"{self.replay_engine.get_status_text()} | Frame {idx}/{total}"
        )

    def _replay_play(self):
        if self.ui_adapter:
            self.replay_engine.start_playback(
                self.root,
                on_tick=self._update_replay_view,
                interval_ms=500,
            )
            return
        self.replay_engine.start_playback(
            self.session_replay_window,
            on_tick=self._update_replay_view,
            interval_ms=500,
        )

    def _replay_pause(self):
        self.replay_engine.pause_playback()

    def _replay_step_forward(self):
        self.replay_engine.pause_playback()
        self.replay_engine.step_forward()
        self._update_replay_view()

    def _replay_step_backward(self):
        self.replay_engine.pause_playback()
        self.replay_engine.step_backward()
        self._update_replay_view()

    def _close_session_replay_window(self):
        self.replay_engine.stop_playback()
        if self.session_replay_window:
            self.session_replay_window.destroy()
            self.session_replay_window = None

    def open_coach_dashboard(self):
        """Open AI Yoga Coach dashboard with insights and recommendations."""
        if self.ui_adapter:
            self.ui_adapter.navigate("coach")
            self.refresh_coach_ui()
            return
        if self.coach_window and self.coach_window.winfo_exists():
            self._refresh_coach_dashboard()
            self.coach_window.focus_force()
            return

        self.coach_window = tk.Toplevel(self.root)
        self.coach_window.title("AI Yoga Coach")
        self.coach_window.geometry("920x640")
        self.coach_window.configure(bg="#1f2a35")

        container = tk.Frame(self.coach_window, bg="#1f2a35")
        container.pack(fill=tk.BOTH, expand=True, padx=12, pady=12)

        header = tk.Frame(container, bg="#1f2a35")
        header.pack(fill=tk.X, pady=(0, 8))
        tk.Label(
            header,
            text="AI Yoga Coach",
            bg="#1f2a35",
            fg="white",
            font=("Arial", 16, "bold"),
        ).pack(side=tk.LEFT)
        tk.Button(
            header,
            text="Refresh",
            command=self._refresh_coach_dashboard,
            bg="#2980b9",
            fg="white",
            font=("Arial", 10, "bold"),
        ).pack(side=tk.RIGHT)

        cards_frame = tk.Frame(container, bg="#1f2a35")
        cards_frame.pack(fill=tk.X, pady=(0, 10))

        self.coach_sessions_var = tk.StringVar(value="0")
        self.coach_accuracy_var = tk.StringVar(value="0%")
        self.coach_improvement_var = tk.StringVar(value="—")
        self.coach_weak_var = tk.StringVar(value="—")

        self._create_dashboard_card(cards_frame, "Sessions", self.coach_sessions_var).pack(
            side=tk.LEFT, fill=tk.BOTH, expand=True, padx=4
        )
        self._create_dashboard_card(cards_frame, "Avg Accuracy", self.coach_accuracy_var).pack(
            side=tk.LEFT, fill=tk.BOTH, expand=True, padx=4
        )
        self._create_dashboard_card(cards_frame, "Monthly Trend", self.coach_improvement_var).pack(
            side=tk.LEFT, fill=tk.BOTH, expand=True, padx=4
        )
        self._create_dashboard_card(cards_frame, "Focus Pose", self.coach_weak_var).pack(
            side=tk.LEFT, fill=tk.BOTH, expand=True, padx=4
        )

        body = tk.Frame(container, bg="#1f2a35")
        body.pack(fill=tk.BOTH, expand=True)

        insights_frame = tk.LabelFrame(
            body,
            text="Personalized Insights",
            bg="#2d3e50",
            fg="white",
            font=("Arial", 11, "bold"),
        )
        insights_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 6))

        self.coach_insights_text = tk.Text(
            insights_frame,
            bg="#34495e",
            fg="#ecf0f1",
            font=("Arial", 10),
            wrap=tk.WORD,
            state=tk.DISABLED,
        )
        self.coach_insights_text.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)

        rec_frame = tk.LabelFrame(
            body,
            text="Recommendations",
            bg="#2d3e50",
            fg="#2ecc71",
            font=("Arial", 11, "bold"),
        )
        rec_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(6, 0))

        self.coach_recommendations_text = tk.Text(
            rec_frame,
            bg="#34495e",
            fg="#a8e6cf",
            font=("Arial", 10),
            wrap=tk.WORD,
            state=tk.DISABLED,
        )
        self.coach_recommendations_text.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)

        self._refresh_coach_dashboard()

    def _refresh_coach_dashboard(self):
        """Reload coaching analytics from progress database."""
        report = self.coach_engine.build_coaching_report()

        self.coach_sessions_var.set(str(report["summary"].get("total_sessions", 0)))
        self.coach_accuracy_var.set(f'{report["summary"].get("avg_accuracy", 0):.1f}%')

        improvement = report.get("improvement", {})
        delta = improvement.get("monthly_delta_percent")
        if delta is not None:
            sign = "+" if delta > 0 else ""
            self.coach_improvement_var.set(f"{sign}{delta:.1f}%")
        else:
            self.coach_improvement_var.set("—")

        weak = report.get("weak_poses", [])
        self.coach_weak_var.set(weak[0]["pose_name"] if weak else "—")

        self.coach_insights_text.config(state=tk.NORMAL)
        self.coach_insights_text.delete(1.0, tk.END)
        if report.get("insights"):
            for line in report["insights"]:
                self.coach_insights_text.insert(tk.END, f"• {line}\n\n")
        else:
            self.coach_insights_text.insert(
                tk.END,
                self.coach_engine.format_dashboard_text(report),
            )
        self.coach_insights_text.config(state=tk.DISABLED)

        self.coach_recommendations_text.config(state=tk.NORMAL)
        self.coach_recommendations_text.delete(1.0, tk.END)
        self.coach_recommendations_text.insert(
            tk.END,
            self.coach_engine.format_recommendations_text(report),
        )
        self.coach_recommendations_text.config(state=tk.DISABLED)

    def open_analytics_dashboard(self):
        """Open MVC analytics dashboard with Matplotlib visualizations."""
        if self.ui_adapter:
            self.ui_adapter.navigate("analytics")
            self.refresh_analytics_ui()
            return
        self.analytics_controller.open_dashboard()

    def refresh_analytics_ui(self) -> None:
        """Refresh embedded analytics page (CustomTkinter)."""
        panel = getattr(self.ui_adapter.shell, "analytics_panel", None)
        if not panel:
            return
        report = self.analytics_engine.build_analytics_report(user_email=self.user_email)
        if self.analytics_controller._current_figures:
            self.analytics_engine.close_figures(self.analytics_controller._current_figures)
        figures = self.analytics_engine.build_charts(report=report)
        self.analytics_controller._current_report = report
        self.analytics_controller._current_figures = figures
        panel.update_metrics(report["metrics"])
        panel.update_charts(figures)

    def refresh_dashboard_ui(self) -> None:
        """Refresh dashboard page data."""
        stats = self.progress_store.get_dashboard_stats(self.user_email)
        trend = self.progress_store.get_accuracy_trend(limit=14, user_email=self.user_email)
        rec_report = self.recommendation_engine.build_recommendation_report(self.user_email)
        lines = []
        trend_analysis = rec_report.get("accuracy_trend", {})
        if trend_analysis.get("label"):
            lines.append(trend_analysis["label"] + "\n")
        for row in trend:
            bar = "█" * max(1, int(row["avg_accuracy"] // 5))
            lines.append(
                f'{row["day"]}  |  {row["avg_accuracy"]:5.1f}%  | {bar} ({row["sessions"]} sessions)'
            )
        if not lines:
            lines = ["No session history yet."]
        rec_text = self.recommendation_engine.format_dashboard_text(rec_report)
        if self.ui_adapter:
            self.ui_adapter.update_dashboard(stats, "\n".join(lines), rec_text, rec_report)

    # ---- Wellness plan (goal-based recommendations) ----

    def _show_plan_text(self, text: str) -> None:
        box = self.ui_adapter.shell.widgets.get("plan_text_box") if self.ui_adapter else None
        if not box:
            return
        box.configure(state="normal")
        box.delete("0.0", "end")
        box.insert("0.0", text)
        box.configure(state="disabled")

    def generate_wellness_plan(self) -> None:
        """Build and display a plan from the questionnaire; save to profile."""
        if not self.ui_adapter:
            return
        from wellness_plan import build_plan, format_plan_text

        w = self.ui_adapter.shell.widgets
        goal = w["plan_goal_var"].get()
        level = w["plan_level_var"].get()
        minutes = int(w["plan_minutes_var"].get())

        plan = build_plan(goal, level, minutes)
        self._active_plan = plan
        self._show_plan_text(format_plan_text(plan))

        start_btn = w.get("plan_start_btn")
        if start_btn:
            start_btn.configure(state="normal")

        if self.user_email:
            from ui.auth.service import save_user_profile

            save_user_profile(
                self.user_email,
                {"goal": goal, "level": level, "minutes": minutes},
            )

    def load_saved_plan(self) -> bool:
        """Restore the saved plan on login. Returns True if a profile exists."""
        if not self.ui_adapter or not self.user_email:
            return False
        from ui.auth.service import get_user_profile

        profile = get_user_profile(self.user_email)
        if not profile.get("goal"):
            return False

        from wellness_plan import build_plan, format_plan_text

        w = self.ui_adapter.shell.widgets
        w["plan_goal_var"].set(profile["goal"])
        w["plan_level_var"].set(profile.get("level", "Beginner"))
        w["plan_minutes_var"].set(str(profile.get("minutes", 20)))

        plan = build_plan(
            profile["goal"], profile.get("level", "Beginner"), profile.get("minutes", 20)
        )
        self._active_plan = plan
        self._show_plan_text(format_plan_text(plan))
        start_btn = w.get("plan_start_btn")
        if start_btn:
            start_btn.configure(state="normal")
        return True

    def start_plan_guided_practice(self) -> None:
        """Use the plan's poses as the guided session flow on Live Trainer."""
        plan = getattr(self, "_active_plan", None)
        if not plan:
            messagebox.showinfo("My Plan", "Create your plan first.")
            return
        self.guided_flow = [name for name, _hold in plan["main"]]
        self.target_hold_time = float(plan["main"][0][1])
        if self.ui_adapter:
            self.ui_adapter.navigate("live")
        if not self.is_camera_running:
            self.start_webcam()
        if self.is_camera_running and not self.guided_mode_active:
            self.toggle_guided_session()

    def _on_voice_coach_status(self, status: str) -> None:
        if self.ui_adapter:
            self.root.after(0, lambda: self.ui_adapter.update_voice_coach_status(status))

    def _on_voice_coach_turn(self, turn: Dict) -> None:
        if self.ui_adapter:
            self.root.after(0, lambda: self.ui_adapter.append_voice_coach_turn(turn))

    def start_voice_coach_question(self) -> None:
        """Listen from mic, or answer typed text if the user already entered a question."""
        if self.voice_coach_session.is_busy:
            messagebox.showinfo("Voice Coach", "Please wait for the current response to finish.")
            return
        if self.ui_adapter and getattr(self.ui_adapter.shell, "_active_page", "") == "coach":
            typed = self.ui_adapter.get_voice_question_text()
            if typed:
                self.ui_adapter.clear_voice_question_entry()
                self.ask_voice_coach_text(typed)
                return
        self.voice_coach_session.ask_with_voice()

    def ask_voice_coach_text(self, question: str) -> None:
        """Answer a typed coaching question and speak the response."""
        q = (question or "").strip()
        if not q:
            messagebox.showwarning("Voice Coach", "Enter a question first.")
            return
        self.voice_coach_session.ask_with_text(q, speak=True)

    def refresh_coach_ui(self) -> None:
        """Refresh AI coach page."""
        report = self.coach_engine.build_coaching_report(self.user_email)
        insights = "\n".join(f"• {x}\n" for x in report.get("insights", [])) or self.coach_engine.format_dashboard_text(report)
        recs = self.coach_engine.format_recommendations_text(report)
        if self.ui_adapter:
            self.ui_adapter.update_coach(insights, recs)
            self._sync_voice_coach_status()

    def _sync_voice_coach_status(self) -> None:
        """Update Voice AI Coach status from microphone availability."""
        if not self.ui_adapter:
            return
        stt = self.voice_coach_session.manager.stt
        if stt.is_available:
            self.ui_adapter.update_voice_coach_status(
                "Ready — tap Ask with Voice or type below"
            )
        else:
            self.ui_adapter.update_voice_coach_status(stt.unavailable_reason)

    def switch_theme(self, theme_name: str) -> None:
        """Switch light/dark theme (UI only)."""
        if hasattr(self.root, "destroy"):
            pass
        ctk = __import__("customtkinter")
        if self.ui_adapter:
            self.ui_adapter.shell.apply_theme(theme_name)

    def logout(self) -> None:
        self.on_closing()

    # ---- Authorization: admin user management ----

    def _require_admin(self) -> bool:
        """Authorization guard for admin-only actions."""
        if self.user_role == "admin":
            return True
        messagebox.showerror(
            "Access Denied",
            "Administrator privileges are required for this action.",
        )
        return False

    def _admin_target_email(self) -> str:
        entry = self.ui_adapter.shell.widgets.get("admin_email_entry") if self.ui_adapter else None
        return entry.get().strip().lower() if entry else ""

    def admin_refresh_users(self) -> None:
        """Populate the admin panel with all registered accounts."""
        if not self._require_admin() or not self.ui_adapter:
            return
        from ui.auth.service import list_users

        box = self.ui_adapter.shell.widgets.get("admin_users_box")
        if not box:
            return
        lines = [f"{'ROLE':<8} {'EMAIL':<34} NAME"]
        lines.append("-" * 60)
        for u in list_users():
            lines.append(f"{u['role']:<8} {u['email']:<34} {u['name']}")
        box.configure(state="normal")
        box.delete("0.0", "end")
        box.insert("0.0", "\n".join(lines))
        box.configure(state="disabled")

    def _admin_change_role(self, role: str) -> None:
        if not self._require_admin():
            return
        from ui.auth.service import set_user_role

        email = self._admin_target_email()
        if not email:
            messagebox.showwarning("User Management", "Enter the user's email first.")
            return
        ok, msg = set_user_role(email, role)
        (messagebox.showinfo if ok else messagebox.showerror)("User Management", msg)
        if ok:
            self.admin_refresh_users()

    def admin_promote_user(self) -> None:
        self._admin_change_role("admin")

    def admin_demote_user(self) -> None:
        self._admin_change_role("user")

    def admin_delete_user(self) -> None:
        if not self._require_admin():
            return
        from ui.auth.service import delete_user

        email = self._admin_target_email()
        if not email:
            messagebox.showwarning("User Management", "Enter the user's email first.")
            return
        if email == (self.user_email or "").lower():
            messagebox.showerror("User Management", "You cannot delete your own account while signed in.")
            return
        if not messagebox.askyesno(
            "Confirm Delete", f"Delete account '{email}'?\n\nThis cannot be undone."
        ):
            return
        ok, msg = delete_user(email)
        (messagebox.showinfo if ok else messagebox.showerror)("User Management", msg)
        if ok:
            self.admin_refresh_users()

    def open_progress_dashboard(self):
        """Open dashboard showing session metrics and trend data."""
        if self.ui_adapter:
            self.ui_adapter.navigate("dashboard")
            self.refresh_dashboard_ui()
            return
        if self.dashboard_window and self.dashboard_window.winfo_exists():
            self._refresh_dashboard()
            self.dashboard_window.focus_force()
            return

        self.dashboard_window = tk.Toplevel(self.root)
        self.dashboard_window.title("Progress Dashboard")
        self.dashboard_window.geometry("960x680")
        self.dashboard_window.configure(bg="#1f2a35")

        container = tk.Frame(self.dashboard_window, bg="#1f2a35")
        container.pack(fill=tk.BOTH, expand=True, padx=12, pady=12)

        header = tk.Frame(container, bg="#1f2a35")
        header.pack(fill=tk.X, pady=(0, 8))
        tk.Label(
            header,
            text="Progress Dashboard",
            bg="#1f2a35",
            fg="white",
            font=("Arial", 16, "bold"),
        ).pack(side=tk.LEFT)
        tk.Button(
            header,
            text="Refresh",
            command=self._refresh_dashboard,
            bg="#2980b9",
            fg="white",
            font=("Arial", 10, "bold"),
        ).pack(side=tk.RIGHT)

        cards_frame = tk.Frame(container, bg="#1f2a35")
        cards_frame.pack(fill=tk.X, pady=(0, 10))

        self.dashboard_total_var = tk.StringVar(value="0")
        self.dashboard_avg_var = tk.StringVar(value="0.0%")
        self.dashboard_best_pose_var = tk.StringVar(value="N/A")
        self.dashboard_best_hold_var = tk.StringVar(value="0.0s")
        self.dashboard_stability_var = tk.StringVar(value="—")
        self.dashboard_next_pose_var = tk.StringVar(value="—")

        self._create_dashboard_card(cards_frame, "Total Sessions", self.dashboard_total_var).pack(
            side=tk.LEFT, fill=tk.BOTH, expand=True, padx=3
        )
        self._create_dashboard_card(cards_frame, "Average Accuracy", self.dashboard_avg_var).pack(
            side=tk.LEFT, fill=tk.BOTH, expand=True, padx=3
        )
        self._create_dashboard_card(cards_frame, "Stability Score", self.dashboard_stability_var).pack(
            side=tk.LEFT, fill=tk.BOTH, expand=True, padx=3
        )
        self._create_dashboard_card(cards_frame, "Next Pose", self.dashboard_next_pose_var).pack(
            side=tk.LEFT, fill=tk.BOTH, expand=True, padx=3
        )
        self._create_dashboard_card(cards_frame, "Best Hold", self.dashboard_best_hold_var).pack(
            side=tk.LEFT, fill=tk.BOTH, expand=True, padx=3
        )

        body = tk.Frame(container, bg="#1f2a35")
        body.pack(fill=tk.BOTH, expand=True)

        trend_frame = tk.LabelFrame(
            body,
            text="Accuracy Trend (Recent Days)",
            bg="#2d3e50",
            fg="white",
            font=("Arial", 11, "bold"),
        )
        trend_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 6))

        self.dashboard_trend_text = tk.Text(
            trend_frame,
            bg="#34495e",
            fg="#ecf0f1",
            relief=tk.FLAT,
            font=("Consolas", 10),
            state=tk.DISABLED,
            width=38,
        )
        self.dashboard_trend_text.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)

        rec_frame = tk.LabelFrame(
            body,
            text="Personalized Recommendations",
            bg="#2d3e50",
            fg="#2ecc71",
            font=("Arial", 11, "bold"),
        )
        rec_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(6, 0))

        self.dashboard_recommendations_text = tk.Text(
            rec_frame,
            bg="#34495e",
            fg="#a8e6cf",
            relief=tk.FLAT,
            font=("Consolas", 10),
            wrap=tk.WORD,
            state=tk.DISABLED,
        )
        self.dashboard_recommendations_text.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)

        self._refresh_dashboard()

    def _create_dashboard_card(self, parent, label, value_var):
        card = tk.Frame(parent, bg="#2d3e50", relief=tk.RAISED, bd=1)
        tk.Label(
            card,
            text=label,
            bg="#2d3e50",
            fg="#bdc3c7",
            font=("Arial", 10),
        ).pack(anchor=tk.W, padx=10, pady=(8, 0))
        tk.Label(
            card,
            textvariable=value_var,
            bg="#2d3e50",
            fg="white",
            font=("Arial", 16, "bold"),
        ).pack(anchor=tk.W, padx=10, pady=(2, 10))
        return card

    def _refresh_dashboard(self):
        stats = self.progress_store.get_dashboard_stats()
        trend = self.progress_store.get_accuracy_trend(limit=14)
        rec_report = self.recommendation_engine.build_recommendation_report()

        self.dashboard_total_var.set(str(stats["total_sessions"]))
        self.dashboard_avg_var.set(f'{stats["avg_accuracy"]:.1f}%')
        self.dashboard_best_pose_var.set(stats["best_pose"])
        self.dashboard_best_hold_var.set(f'{stats["best_hold"]:.1f}s')
        self.dashboard_stability_var.set(
            f'{rec_report.get("stability_score", 0):.1f}%'
        )
        next_pose = rec_report.get("next_pose", {})
        self.dashboard_next_pose_var.set(next_pose.get("pose_name", "—"))

        self.dashboard_trend_text.config(state=tk.NORMAL)
        self.dashboard_trend_text.delete(1.0, tk.END)
        if not trend:
            self.dashboard_trend_text.insert(tk.END, "No session history yet.")
        else:
            trend_label = rec_report.get("accuracy_trend", {}).get("label", "")
            if trend_label:
                self.dashboard_trend_text.insert(tk.END, f"{trend_label}\n\n")
            for row in trend:
                bar = "█" * max(1, int(row["avg_accuracy"] // 5))
                self.dashboard_trend_text.insert(
                    tk.END,
                    f'{row["day"]}  |  {row["avg_accuracy"]:5.1f}%  | {bar} ({row["sessions"]} sessions)\n',
                )
        self.dashboard_trend_text.config(state=tk.DISABLED)

        if hasattr(self, "dashboard_recommendations_text"):
            self.dashboard_recommendations_text.config(state=tk.NORMAL)
            self.dashboard_recommendations_text.delete(1.0, tk.END)
            self.dashboard_recommendations_text.insert(
                tk.END,
                self.recommendation_engine.format_dashboard_text(rec_report),
            )
            self.dashboard_recommendations_text.config(state=tk.DISABLED)

    def toggle_guided_session(self):
        """Start/stop a guided flow mode that advances pose-by-pose."""
        if self.guided_mode_active:
            self._finish_guided_session(cancelled=True)
            return

        if not self.is_camera_running:
            messagebox.showinfo(
                "Guided Session",
                "Start the webcam first — guided mode tracks your pose live.",
            )
            return

        self.guided_mode_active = True
        self.guided_step_idx = 0
        self.guided_transition_until = None
        self.guided_session_started_at = time.time()
        self.guided_completed = []
        if getattr(self, "guided_button", None):
            self.guided_button.config(text="🛑 Stop Guided Session", bg="#c0392b")
        if self.ui_adapter:
            self.ui_adapter.set_guided_button(True)
            self.ui_adapter.set_guided_status(
                "Guided Mode: Active — align to the target pose.", "active"
            )
            self.ui_adapter.set_pose_selection(self.guided_flow[0])
        else:
            if self.guided_status_label:
                self.guided_status_label.config(
                    text="Guided Mode: Active - align to the target pose.",
                    fg="#2ecc71",
                )
            self.pose_var.set(self.guided_flow[0])
        self.audio_feedback.speak(
            f"Guided session started. Begin with {self.guided_flow[0]}."
        )

    def _run_guided_step(self, detected_pose, confidence):
        """Advance guided flow based on hold completion and transition timing."""
        if not self.guided_mode_active:
            return

        now = time.time()
        current_target = self.guided_flow[self.guided_step_idx]

        if self.guided_transition_until:
            remaining = int(max(0, self.guided_transition_until - now))
            if remaining > 0:
                msg = f"Guided Mode: Next pose in {remaining}s"
                if self.ui_adapter:
                    self.ui_adapter.set_guided_status(msg, "warn")
                elif self.guided_status_label:
                    self.guided_status_label.config(text=msg, fg="#f1c40f")
                return

            self.guided_transition_until = None
            if self.ui_adapter:
                self.ui_adapter.set_pose_selection(current_target)
            else:
                self.pose_var.set(current_target)
            self._reset_hold_tracking()
            self.audio_feedback.speak(f"Next pose: {current_target}. Inhale and align.")
            return

        status_text = (
            f"Guided Mode: Target {current_target} | "
            f"Hold {self.current_hold_time:.1f}/{self.target_hold_time:.0f}s"
        )
        if self.ui_adapter:
            self.ui_adapter.set_guided_status(
                status_text,
                "match" if detected_pose == current_target else "mismatch",
            )
        elif self.guided_status_label:
            self.guided_status_label.config(
                text=status_text,
                fg="#2ecc71" if detected_pose == current_target else "#f39c12",
            )

        if detected_pose != current_target or confidence < self.hold_threshold:
            return

        if self.current_hold_time >= self.target_hold_time:
            self.guided_completed.append(current_target)
            self.guided_step_idx += 1
            if self.guided_step_idx >= len(self.guided_flow):
                self._finish_guided_session(cancelled=False)
                return

            self.guided_transition_until = now + 5.0
            self.audio_feedback.speak("Great hold. Transition in 5 seconds.")

    def _finish_guided_session(self, cancelled, silent: bool = False):
        """End guided mode and optionally show summary."""
        duration = 0.0
        if self.guided_session_started_at:
            duration = max(0.0, time.time() - self.guided_session_started_at)

        completed_count = len(self.guided_completed)
        total = len(self.guided_flow)
        self.guided_mode_active = False
        self.guided_transition_until = None
        if getattr(self, "guided_button", None):
            try:
                self.guided_button.config(text="🧘 Start Guided Session", bg="#9b59b6")
            except Exception:
                pass
        if self.ui_adapter:
            self.ui_adapter.set_guided_button(False)
            self.ui_adapter.set_guided_status("Guided Mode: Off", "idle")
        elif self.guided_status_label:
            try:
                self.guided_status_label.config(text="Guided Mode: Off", fg="#bdc3c7")
            except Exception:
                pass
        if not self._shutting_down:
            if self.ui_adapter:
                self.ui_adapter.set_pose_selection("Auto-Detect")
            elif hasattr(self, "pose_var"):
                self.pose_var.set("Auto-Detect")
            self._reset_hold_tracking()

        if silent or self._shutting_down:
            return

        if cancelled:
            messagebox.showinfo(
                "Guided Session Stopped",
                f"Completed {completed_count}/{total} poses in {duration:.1f}s.",
            )
        else:
            messagebox.showinfo(
                "Guided Session Complete",
                (
                    f"Excellent work!\n\n"
                    f"Completed: {completed_count}/{total} poses\n"
                    f"Session Duration: {duration:.1f}s\n"
                    f"Best Hold: {self.best_hold_time:.1f}s"
                ),
            )

    def open_pose_library(self):
        """Open a browsable pose catalog with difficulty filters."""
        if self.pose_library_window and self.pose_library_window.winfo_exists():
            self.pose_library_window.focus_force()
            return

        self.pose_library_window = tk.Toplevel(self.root)
        self.pose_library_window.title("Pose Library")
        self.pose_library_window.geometry("860x560")
        self.pose_library_window.configure(bg="#1f2a35")

        container = tk.Frame(self.pose_library_window, bg="#1f2a35")
        container.pack(fill=tk.BOTH, expand=True, padx=12, pady=12)

        header = tk.Label(
            container,
            text="Yoga Pose Library",
            bg="#1f2a35",
            fg="white",
            font=("Arial", 16, "bold"),
        )
        header.pack(anchor=tk.W, pady=(0, 8))

        filter_row = tk.Frame(container, bg="#1f2a35")
        filter_row.pack(fill=tk.X, pady=(0, 8))
        tk.Label(
            filter_row,
            text="Difficulty:",
            bg="#1f2a35",
            fg="#dfe6e9",
            font=("Arial", 11),
        ).pack(side=tk.LEFT)

        self.pose_library_difficulty_var = tk.StringVar(value="All")
        difficulty_combo = ttk.Combobox(
            filter_row,
            textvariable=self.pose_library_difficulty_var,
            values=self.pose_library.get_difficulty_levels(),
            state="readonly",
            width=18,
        )
        difficulty_combo.pack(side=tk.LEFT, padx=10)
        difficulty_combo.bind("<<ComboboxSelected>>", self._refresh_pose_library_list)

        body = tk.Frame(container, bg="#1f2a35")
        body.pack(fill=tk.BOTH, expand=True)

        list_frame = tk.Frame(body, bg="#2d3e50")
        list_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))
        tk.Label(
            list_frame,
            text="Poses",
            bg="#2d3e50",
            fg="white",
            font=("Arial", 12, "bold"),
        ).pack(anchor=tk.W, padx=10, pady=(10, 6))

        self.pose_listbox = tk.Listbox(
            list_frame,
            width=28,
            bg="#34495e",
            fg="white",
            selectbackground="#16a085",
            relief=tk.FLAT,
            font=("Arial", 11),
        )
        self.pose_listbox.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))
        self.pose_listbox.bind("<<ListboxSelect>>", self._on_pose_library_selection)

        detail_frame = tk.Frame(body, bg="#2d3e50")
        detail_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        tk.Label(
            detail_frame,
            text="Pose Details",
            bg="#2d3e50",
            fg="white",
            font=("Arial", 12, "bold"),
        ).pack(anchor=tk.W, padx=10, pady=(10, 6))

        self.pose_detail_text = tk.Text(
            detail_frame,
            bg="#34495e",
            fg="#ecf0f1",
            relief=tk.FLAT,
            wrap=tk.WORD,
            font=("Arial", 10),
            state=tk.DISABLED,
        )
        self.pose_detail_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))

        action_row = tk.Frame(detail_frame, bg="#2d3e50")
        action_row.pack(fill=tk.X, padx=10, pady=(0, 10))
        tk.Button(
            action_row,
            text="Use This Pose",
            command=self._use_selected_pose_from_library,
            bg="#16a085",
            fg="white",
            font=("Arial", 10, "bold"),
            relief=tk.FLAT,
            padx=12,
            pady=6,
        ).pack(side=tk.LEFT)

        self._refresh_pose_library_list()

    def _refresh_pose_library_list(self, event=None):
        """Refresh pose list according to selected difficulty."""
        if not hasattr(self, "pose_listbox"):
            return

        difficulty = self.pose_library_difficulty_var.get()
        poses = self.pose_library.filter_by_difficulty(difficulty)
        self.filtered_pose_records = poses

        self.pose_listbox.delete(0, tk.END)
        for pose in poses:
            self.pose_listbox.insert(tk.END, pose.get("name", "Unnamed Pose"))

        if poses:
            self.pose_listbox.selection_set(0)
            self._show_pose_details(poses[0])
        else:
            self._show_pose_details(None)

    def _on_pose_library_selection(self, event=None):
        """Display details for selected pose from the list."""
        selection = self.pose_listbox.curselection()
        if not selection:
            return
        pose = self.filtered_pose_records[selection[0]]
        self._show_pose_details(pose)

    def _use_selected_pose_from_library(self):
        """Apply the selected library pose to the Live Trainer dropdown."""
        if not hasattr(self, "pose_listbox"):
            return
        selection = self.pose_listbox.curselection()
        if not selection:
            messagebox.showinfo("Pose Library", "Select a pose from the list first.")
            return
        pose = self.filtered_pose_records[selection[0]]
        pose_name = pose.get("name", "Auto-Detect")
        if self.ui_adapter:
            self.ui_adapter.set_pose_selection(pose_name)
        elif hasattr(self, "pose_var"):
            self.pose_var.set(pose_name)
        if self.pose_library_window and self.pose_library_window.winfo_exists():
            self.pose_library_window.destroy()
            self.pose_library_window = None
        if self.current_image is not None:
            self.analyze_pose()
        else:
            messagebox.showinfo(
                "Pose Selected",
                f"'{pose_name}' is now selected.\nUpload a photo or start webcam to analyze.",
            )

    def _show_pose_details(self, pose):
        """Render a formatted pose summary inside details panel."""
        self.pose_detail_text.config(state=tk.NORMAL)
        self.pose_detail_text.delete(1.0, tk.END)

        if not pose:
            self.pose_detail_text.insert(tk.END, "No poses found for this filter.")
            self.pose_detail_text.config(state=tk.DISABLED)
            return

        name = pose.get("name", "Unknown Pose")
        difficulty = pose.get("difficulty", "Unknown")
        description = pose.get("description", "No description available.")
        benefits = pose.get("benefits", [])
        mistakes = pose.get("common_mistakes", [])
        variations = pose.get("variations", [])
        ideal_angles = pose.get("ideal_joint_angles", {})

        lines = [
            f"Name: {name}",
            f"Difficulty: {difficulty}",
            "",
            "Description:",
            f"  {description}",
            "",
            "Benefits:",
        ]
        lines.extend([f"  - {item}" for item in benefits] or ["  - Not available"])
        lines.append("")
        lines.append("Common Mistakes:")
        lines.extend([f"  - {item}" for item in mistakes] or ["  - Not available"])
        lines.append("")
        lines.append("Pose Variations:")
        lines.extend([f"  - {item}" for item in variations] or ["  - Not available"])
        lines.append("")
        lines.append("Ideal Joint Angles:")
        for joint_name, joint_value in ideal_angles.items():
            lines.append(f"  - {joint_name}: {joint_value}")

        self.pose_detail_text.insert(1.0, "\n".join(lines))
        self.pose_detail_text.config(state=tk.DISABLED)
    
    def toggle_webcam(self):
        """Start or stop webcam streaming and live analysis"""
        if self.is_camera_running:
            self.stop_webcam()
        else:
            self.start_webcam()

    def start_webcam(self):
        """Initialize webcam capture and start processing loop"""
        try:
            # Prefer DirectShow on Windows to avoid long startup delays
            self.cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
            if not self.cap.isOpened():
                # Fallback to default backend
                self.cap.release()
                self.cap = cv2.VideoCapture(0)

            if not self.cap.isOpened():
                raise RuntimeError("Could not access webcam. Is it connected and free?")

            # Prefer a reasonable resolution for clarity
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 960)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

            self.is_camera_running = True
            if self.ui_adapter:
                self.ui_adapter.set_webcam_button(True)
                self.ui_adapter.set_webcam_status(
                    "Webcam running — align yourself in view", "running"
                )
                self.ui_adapter.set_calibration_status("stand neutrally for checks", False)
                self.ui_adapter.set_analyze_enabled(False)
                self.ui_adapter.set_clear_enabled(True)
            else:
                self.webcam_button.config(text="⏹ Stop Webcam", bg="#c0392b")
                self.webcam_status.config(text="Webcam running - align yourself in view", fg="#2ecc71")
                self.calibration_status_label.config(text="Calibration: stand neutrally for checks", fg="#f1c40f")
                self.upload_button.config(state=tk.DISABLED)
                self.analyze_button.config(state=tk.DISABLED)
                self.clear_button.config(state=tk.NORMAL)
            self.webcam_failures = 0
            self.webcam_session_started_at = time.time()

            self.pose_detector_stream.reset_smoothing()
            self.scoring_engine.reset_stability_session()
            self.session_recorder.start("webcam", user_email=self.user_email)
            self.process_webcam_frame()
        except Exception as exc:
            self.is_camera_running = False
            self.cap = None
            messagebox.showerror("Webcam Error", str(exc))

    def stop_webcam(self, update_ui: bool = True):
        """Stop webcam loop and release resources."""
        silent = self._shutting_down or not update_ui
        if self.guided_mode_active:
            self._finish_guided_session(cancelled=True, silent=silent)
        self.is_camera_running = False
        if self.webcam_job:
            try:
                self.root.after_cancel(self.webcam_job)
            except Exception:
                pass
            self.webcam_job = None
        if self.cap:
            try:
                self.cap.release()
            except Exception:
                pass
            self.cap = None

        if update_ui and not self._shutting_down:
            if self.ui_adapter:
                self.ui_adapter.set_webcam_button(False)
                self.ui_adapter.set_webcam_status("Webcam idle", "idle")
                self.ui_adapter.set_calibration_status("not started", True)
                self.ui_adapter.set_analyze_enabled(self.current_image is not None)
                self.ui_adapter.set_clear_enabled(self.current_image is not None)
            else:
                try:
                    self.webcam_button.config(text="🎥 Start Webcam", bg="#8e44ad")
                    self.webcam_status.config(text="Webcam idle", fg="#bdc3c7")
                    self.calibration_status_label.config(text="Calibration: not started", fg="#95a5a6")
                    self.upload_button.config(state=tk.NORMAL)
                    self.analyze_button.config(state=tk.DISABLED)
                except Exception:
                    pass
        try:
            self.session_recorder.stop()
        except Exception:
            pass
        self.scoring_engine.log_session_stability(session_type="webcam")
        if self.webcam_session_started_at and self.current_pose != "Unknown":
            session_duration = max(0.0, time.time() - self.webcam_session_started_at)
            rule_score = (
                self.last_scoring.get("rule_based_score")
                if self.last_scoring
                else self.confidence * 100
            )
            self.progress_store.log_session(
                pose_name=self.current_pose,
                accuracy_score=rule_score,
                hold_time=self.best_hold_time,
                session_duration=session_duration,
                user_email=self.user_email,
            )
        self.webcam_session_started_at = None

    def process_webcam_frame(self):
        """Read a frame from webcam, run detection, and update UI"""
        if self._shutting_down or not self.is_camera_running or not self.cap:
            return

        try:
            ret, frame = self.cap.read()
            if not ret:
                self.webcam_failures += 1
                if self.webcam_failures >= 3:
                    self.stop_webcam()
                    messagebox.showerror(
                        "Webcam Error",
                        "Webcam is not responding. Please ensure no other app is using it, then restart.",
                    )
                    return
                # Retry after a short delay
                self.webcam_job = self.root.after(100, self.process_webcam_frame)
                return

            # Reset failure counter on success
            self.webcam_failures = 0

            frame = cv2.flip(frame, 1)  # mirror for a natural experience

            landmarks, confidence, mp_landmarks = self.pose_detector_stream.detect(frame)
            self.confidence = confidence

            angles = {}
            feedback_messages = []
            detected_pose = "Unknown"

            if landmarks:
                calibration = self.calibration_system.assess(landmarks, frame.shape)
                calibration_text = calibration["messages"][0]
                if self.ui_adapter:
                    self.ui_adapter.set_calibration_status(
                        calibration_text, calibration.get("ok", False)
                    )
                else:
                    calibration_color = "#2ecc71" if calibration.get("ok") else "#f39c12"
                    self.calibration_status_label.config(
                        text=f"Calibration: {calibration_text}",
                        fg=calibration_color,
                    )

                calculated_angles = calculate_all_angles(landmarks)
                angles = calculated_angles if calculated_angles else {}
                for joint in ["knee", "elbow", "shoulder", "hip"]:
                    if angles.get(joint) is None:
                        angles[joint] = {}
                selected_pose = self._get_selected_pose()
                if selected_pose == "Auto-Detect":
                    detected_pose = recognize_pose(angles, landmarks)
                else:
                    detected_pose = selected_pose

                self.current_pose = detected_pose
                self._set_detected_pose(detected_pose)
                self._update_hold_tracking(detected_pose, confidence)
                self._run_guided_step(detected_pose, confidence)

                # Draw overlays
                frame = self.skeleton_drawer.draw_skeleton(frame, landmarks)
                frame = self.skeleton_drawer.draw_angles(frame, angles, landmarks)
                frame = self.skeleton_drawer.draw_confidence(frame, confidence)
                frame = self.skeleton_drawer.draw_pose_name(frame, detected_pose)

                feedback_messages = self.feedback_engine.analyze_pose(
                    landmarks, angles, detected_pose
                )
                safety_events = self.safety_monitor.evaluate(angles)
                for event in safety_events:
                    feedback_messages.append(event["message"])
                    self.progress_store.log_safety_event(
                        event_type=event["event_type"],
                        pose_name=detected_pose,
                        severity=event["severity"],
                        details=event["message"],
                    )

                if feedback_messages:
                    self.audio_feedback.speak(feedback_messages[0])

                self.current_landmarks = landmarks
                self.current_angles = angles
                self.last_scoring = self.scoring_engine.evaluate(
                    landmarks,
                    angles,
                    detected_pose,
                    detection_confidence=confidence,
                )

                self.session_recorder.record_snapshot(
                    pose_name=detected_pose,
                    accuracy_score=confidence,
                    landmarks=landmarks,
                    feedback_messages=feedback_messages,
                )
            else:
                self.last_scoring = {}
                feedback_messages = ["Move fully into the camera frame and ensure good lighting."]
                self._reset_hold_tracking()
                if self.ui_adapter:
                    self.ui_adapter.set_calibration_status(
                        "waiting for full body visibility", False
                    )
                else:
                    self.calibration_status_label.config(
                        text="Calibration: waiting for full body visibility",
                        fg="#e67e22",
                    )
                if self.guided_mode_active and self.guided_status_label:
                    self.guided_status_label.config(
                        text="Guided Mode: person not fully visible. Re-enter frame.",
                        fg="#e67e22",
                    )

            self.last_processed_frame = frame.copy()
            self.display_image(frame)
            self.update_ui(
                confidence, angles, feedback_messages, self.last_scoring
            )

            # schedule next frame
            self.webcam_job = self.root.after(15, self.process_webcam_frame)
        except Exception as exc:
            self.stop_webcam()
            messagebox.showerror("Webcam Error", f"Unexpected issue: {exc}")
    
    def _reset_score_labels(self):
        """Clear ML, rule-based, and stability score displays."""
        if self.ui_adapter:
            self.ui_adapter._update_scoring_labels({})
            return
        self.rule_score_label.config(text="Rule-Based Score: —")
        self.predicted_score_label.config(text="Predicted Score: —")
        self.model_confidence_label.config(text="Model Confidence: —")
        self.current_stability_label.config(text="Current Stability: —")
        self.avg_stability_label.config(text="Average Stability: —")
        self.stability_trend_label.config(text="Improvement Trend: —")

    def _update_score_labels(self, scoring: Dict):
        """Update pose quality score panel from scoring engine output."""
        if not scoring:
            self._reset_score_labels()
            return
        if self.ui_adapter:
            self.ui_adapter._update_scoring_labels(scoring)
            return
        rule = scoring.get("rule_based_score")
        predicted = scoring.get("predicted_score")
        model_conf = scoring.get("model_confidence")
        ml_ok = scoring.get("ml_available", False)

        if rule is not None:
            self.rule_score_label.config(text=f"Rule-Based Score: {rule:.1f}%")
        if predicted is not None:
            pred_color = "#1abc9c" if predicted >= 70 else "#f39c12" if predicted >= 50 else "#e74c3c"
            suffix = "" if ml_ok else " (fallback)"
            self.predicted_score_label.config(
                text=f"Predicted Score: {predicted:.1f}%{suffix}",
                fg=pred_color,
            )
        if model_conf is not None and ml_ok:
            self.model_confidence_label.config(
                text=f"Model Confidence: {model_conf:.1f}%"
            )
        elif not ml_ok:
            self.model_confidence_label.config(text="Model Confidence: training…")

        current_stab = scoring.get("current_stability")
        avg_stab = scoring.get("average_stability")
        if current_stab is not None:
            stab_color = (
                "#9b59b6" if current_stab >= 70
                else "#f39c12" if current_stab >= 50
                else "#e74c3c"
            )
            self.current_stability_label.config(
                text=f"Current Stability: {current_stab:.1f}%",
                fg=stab_color,
            )
        if avg_stab is not None:
            self.avg_stability_label.config(
                text=f"Average Stability: {avg_stab:.1f}%"
            )
        trend_label = scoring.get("stability_trend_label")
        if trend_label:
            self.stability_trend_label.config(
                text=f"Improvement Trend: {trend_label}"
            )

    def update_ui(self, confidence, angles, feedback_messages, scoring=None):
        """Update UI elements with current data"""
        if self.ui_adapter:
            self.ui_adapter.update_live_metrics(
                confidence,
                angles,
                feedback_messages,
                scoring,
                self.current_pose or "Unknown",
            )
            return
        # Update detection confidence (MediaPipe visibility)
        conf_percent = confidence * 100
        color = '#27ae60' if conf_percent > 70 else '#f39c12' if conf_percent > 50 else '#e74c3c'
        self.confidence_label.config(text=f"{conf_percent:.1f}%", fg=color)

        self._update_score_labels(scoring or {})
        
        # Update angles display
        self.angles_text.config(state=tk.NORMAL)
        self.angles_text.delete(1.0, tk.END)
        
        angles_str = ""
        if angles.get('knee'):
            knee = angles['knee']
            angles_str += f"Knee:\n"
            if knee.get('left'):
                angles_str += f"  Left: {knee['left']:.1f}°\n"
            if knee.get('right'):
                angles_str += f"  Right: {knee['right']:.1f}°\n"
        
        if angles.get('elbow'):
            elbow = angles['elbow']
            angles_str += f"\nElbow:\n"
            if elbow.get('left'):
                angles_str += f"  Left: {elbow['left']:.1f}°\n"
            if elbow.get('right'):
                angles_str += f"  Right: {elbow['right']:.1f}°\n"
        
        if angles.get('shoulder'):
            shoulder = angles['shoulder']
            angles_str += f"\nShoulder:\n"
            if shoulder.get('left'):
                angles_str += f"  Left: {shoulder['left']:.1f}°\n"
            if shoulder.get('right'):
                angles_str += f"  Right: {shoulder['right']:.1f}°\n"
        
        if angles.get('hip'):
            hip = angles['hip']
            angles_str += f"\nHip:\n"
            if hip.get('left'):
                angles_str += f"  Left: {hip['left']:.1f}°\n"
            if hip.get('right'):
                angles_str += f"  Right: {hip['right']:.1f}°\n"
        
        if angles.get('spine') is not None:
            angles_str += f"\nSpine: {angles['spine']:.1f}°\n"
        
        if not angles_str:
            angles_str = "No angle data available"
        
        self.angles_text.insert(1.0, angles_str)
        self.angles_text.config(state=tk.DISABLED)
        
        # Update feedback
        self.feedback_text.config(state=tk.NORMAL)
        self.feedback_text.delete(1.0, tk.END)
        
        if feedback_messages:
            feedback_str = "\n".join([f"• {msg}" for msg in feedback_messages])
            self.feedback_text.insert(1.0, feedback_str)
        else:
            self.feedback_text.insert(1.0, "No feedback available. Upload an image and analyze to get feedback.")
        
        self.feedback_text.config(state=tk.DISABLED)

    def _update_hold_tracking(self, pose_name, confidence):
        """Track active hold duration when confidence remains above threshold."""
        if pose_name == "Unknown" or confidence < self.hold_threshold:
            self._reset_hold_tracking()
            return

        now = time.time()
        if self.hold_start_time is None or self.last_hold_pose != pose_name:
            self.hold_start_time = now
            self.last_hold_pose = pose_name
            self.current_hold_time = 0.0
            self.hold_rewarded = False
        else:
            self.current_hold_time = max(0.0, now - self.hold_start_time)

        if self.current_hold_time > self.best_hold_time:
            self.best_hold_time = self.current_hold_time

        if self.current_hold_time >= self.target_hold_time and not self.hold_rewarded:
            self.hold_rewarded = True
            hold_msg = (
                f"Great hold! {pose_name} — {self.current_hold_time:.1f}s"
            )
            if self.ui_adapter and self.is_camera_running:
                self.ui_adapter.set_webcam_status(hold_msg, "running")
                self.audio_feedback.speak(
                    f"Excellent work! You held {pose_name} for {self.current_hold_time:.1f} seconds."
                )
            else:
                messagebox.showinfo(
                    "Great Hold!",
                    f"Excellent work! You held {pose_name} for {self.current_hold_time:.1f} seconds.",
                )

        self._refresh_hold_labels()

    def _reset_hold_tracking(self):
        """Reset current hold state while preserving best hold score."""
        self.hold_start_time = None
        self.last_hold_pose = None
        self.current_hold_time = 0.0
        self.hold_rewarded = False
        self._refresh_hold_labels()

    def _refresh_hold_labels(self):
        """Update hold timer labels in the sidebar."""
        if self.ui_adapter:
            self.ui_adapter.update_hold(
                self.current_hold_time, self.best_hold_time, self.target_hold_time
            )
            return
        self.current_hold_label.config(text=f"Current: {self.current_hold_time:.1f}s")
        self.best_hold_label.config(text=f"Best: {self.best_hold_time:.1f}s")
        self.target_hold_label.config(text=f"Target: {self.target_hold_time:.0f}s")
    
    def shutdown(self) -> None:
        """Release cameras, audio, and background work without blocking the UI."""
        if self._closing:
            return
        self._closing = True
        self._shutting_down = True

        self.stop_webcam(update_ui=False)
        try:
            if self.session_recorder.is_recording:
                self.session_recorder.stop()
        except Exception:
            pass
        try:
            self.replay_engine.stop_playback()
        except Exception:
            pass
        if hasattr(self, "voice_conversation"):
            try:
                self.voice_conversation.tts.shutdown()
            except Exception:
                pass
        try:
            self.audio_feedback.shutdown()
        except Exception:
            pass

    def on_closing(self):
        """Handle logout or window close without freezing."""
        self.shutdown()
        if callable(self.on_logout):
            callback = self.on_logout
            self.on_logout = None
            callback()
        else:
            try:
                self.root.quit()
                self.root.destroy()
            except Exception:
                pass


def main():
    """Main entry point"""
    root = tk.Tk()
    app = YogaAIApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
