"""
SEO/GEO Agent System
====================
4 specialized agents for SEO workflow automation.

Agents:
- DataAgent: Extract data from GSC, GA4, SE Ranking
- AnalysisAgent: Analyze trends, opportunities, issues
- ValidationAgent: Cross-verify data, check cannibalization
- GEOAgent: Track AI presence (ChatGPT, Perplexity, Gemini)

Author: Nadav Digital
Version: 1.0.0
"""

from .base_agent import BaseAgent
from .data_agent import DataAgent
from .validation_agent import ValidationAgent
from .analysis_agent import AnalysisAgent
from .geo_agent import GEOAgent

__all__ = [
    'BaseAgent',
    'DataAgent',
    'ValidationAgent',
    'AnalysisAgent',
    'GEOAgent'
]

__version__ = '1.0.0'
