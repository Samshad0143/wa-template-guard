"""WaTemplateGuard — WhatsApp template + cost checker for India, by Sam."""

from .core import (RATE_CARD, __version__, bsp_comparison, check_template,
                   cost, indian_format, messages_for_budget,
                   normalize_template, rate_freshness_line, send_plan,
                   simulate_window, suggest_clean_body)

__all__ = ["__version__", "RATE_CARD", "bsp_comparison", "check_template",
           "cost", "indian_format", "messages_for_budget",
           "normalize_template", "rate_freshness_line", "send_plan",
           "simulate_window", "suggest_clean_body"]
