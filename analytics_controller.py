"""
Analytics dashboard controller (MVC — Controller layer).

Coordinates AnalyticsEngine (model/logic) and AnalyticsView (presentation).
"""

from __future__ import annotations

from typing import Dict, Optional

import tkinter as tk

from analytics_engine import AnalyticsEngine
from analytics_view import AnalyticsView


class AnalyticsController:
    """Opens, refreshes, and tears down the analytics dashboard."""

    def __init__(
        self,
        root: tk.Tk,
        analytics_engine: AnalyticsEngine,
        user_email: Optional[str] = None,
    ):
        self._engine = analytics_engine
        self._user_email = user_email
        self._view = AnalyticsView(
            parent=root,
            on_refresh=self.refresh,
            on_close=self.close,
        )
        self._current_report: Optional[Dict] = None
        self._current_figures: Optional[Dict] = None

    def open_dashboard(self) -> None:
        """Show analytics page and load latest data."""
        self._view.show()
        self.refresh()

    def refresh(self) -> None:
        """Reload metrics and regenerate charts from the database."""
        if self._current_figures:
            self._engine.close_figures(self._current_figures)

        report = self._engine.build_analytics_report(user_email=self._user_email)
        figures = self._engine.build_charts(report=report)

        self._current_report = report
        self._current_figures = figures

        if self._view.is_open():
            self._view.update_metrics(report["metrics"])
            self._view.update_charts(figures)

    def close(self) -> None:
        """Close dashboard and release chart resources."""
        if self._current_figures:
            self._engine.close_figures(self._current_figures)
            self._current_figures = None
        self._view.destroy()
        self._current_report = None
