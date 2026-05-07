"""
platform/connectors/base.py

The Connector Interface — the contract every data source must implement.

This is the most important platform design decision in Iterstack.
The Analyst Agent never imports GA4, Mixpanel, or any specific data source.
It only ever calls a BaseConnector. That means:
  - Swap data sources without touching agent code
  - Test agents with mock data in CI
  - Let teams plug in their own data source by implementing this interface

Interview talking point:
  "I applied Dependency Inversion here — the high-level agent logic depends
   on an abstraction, not a concrete implementation. That's what makes
   this a platform rather than a script."
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional


@dataclass
class FunnelStep:
    """
    Standardized representation of one funnel step.
    Every connector must return data in this shape.
    This is the contract between the data layer and the agent layer.
    """
    step: str
    current_rate: float
    previous_rate: float
    current_visitors: int
    current_conversions: int
    segments: dict  # e.g. {"mobile": {"rate": 0.42, "prev_rate": 0.53}}


@dataclass
class FunnelReport:
    """
    The full funnel report returned by any connector.
    Analyst Agent always receives this — regardless of data source.
    """
    report_date: str
    source: str          # which connector produced this: "mock", "ga4", "mixpanel"
    funnel_steps: list[FunnelStep]


class BaseConnector(ABC):
    """
    Abstract base class all connectors must implement.

    To add a new data source:
      1. Create a new file in platform/connectors/
      2. Subclass BaseConnector
      3. Implement get_funnel_data()
      4. Register it in config.yaml

    That's it. No agent code changes.
    """

    @abstractmethod
    def get_funnel_data(self, step: Optional[str] = None) -> FunnelReport:
        """
        Fetch funnel data from the data source.

        Args:
            step: specific funnel step name, or None for all steps

        Returns:
            FunnelReport with standardized data
        """
        pass

    @abstractmethod
    def validate_connection(self) -> bool:
        """
        Check that the connector can reach its data source.
        Called on startup before any agent runs.

        Returns:
            True if connection is healthy
        """
        pass

    @property
    @abstractmethod
    def source_name(self) -> str:
        """Human-readable name of this connector e.g. 'Mock', 'GA4', 'Mixpanel'"""
        pass
