"""Abstract base class for all background scanners."""

from abc import ABC, abstractmethod
from typing import Any

from ..models import User, RecommendationCard


class Scanner(ABC):
    """
    Abstract base class for background scanners.
    
    Each scanner analyzes user data to proactively generate recommendation cards
    for the health feed. Scanners should be stateless and idempotent.
    """
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Human-readable name for this scanner."""
        pass
    
    @property
    @abstractmethod
    def description(self) -> str:
        """Description of what this scanner does."""
        pass
    
    @abstractmethod
    async def scan(self, user: User) -> list[RecommendationCard]:
        """
        Scan user data and generate recommendation cards.
        
        Args:
            user: The user to scan for recommendations.
            
        Returns:
            A list of recommendation cards, or empty list if none.
        """
        pass
    
    async def get_context(self, user: User) -> dict[str, Any]:
        """
        Get additional context needed for scanning.
        
        Override this method to fetch external data (e.g., from APIs)
        before scanning. Default implementation returns empty dict.
        
        Args:
            user: The user to get context for.
            
        Returns:
            A dictionary of context data.
        """
        return {}
    
    def __repr__(self) -> str:
        return f"<{self.__class__.__name__}: {self.name}>"
