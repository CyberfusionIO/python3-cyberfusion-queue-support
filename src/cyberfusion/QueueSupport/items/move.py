"""Item."""

import logging
import shutil
from typing import List, Optional

from cyberfusion.QueueSupport.items import _ItemWithPrivilegeDrop
from cyberfusion.QueueSupport.outcomes import MoveItemMoveOutcome

logger = logging.getLogger(__name__)


class MoveItem(_ItemWithPrivilegeDrop):
    """Represents item."""

    def __init__(
        self,
        *,
        source: str,
        destination: str,
        fulfill_as_user: str | None = None,
        reference: Optional[str] = None,
        hide_outcomes: bool = False,
        fail_silently: bool = False,
        fulfill_in_preview: bool = False,
    ) -> None:
        """Set attributes."""
        self.source = source
        self.destination = destination

        super().__init__(
            fulfill_as_user=fulfill_as_user,
            reference=reference,
            hide_outcomes=hide_outcomes,
            fail_silently=fail_silently,
            fulfill_in_preview=fulfill_in_preview,
        )

    @property
    def outcomes(self) -> List[MoveItemMoveOutcome]:
        """Get outcomes of item."""
        outcomes = []

        outcomes.append(
            MoveItemMoveOutcome(source=self.source, destination=self.destination)
        )

        return outcomes

    def _fulfill(self) -> List[MoveItemMoveOutcome]:
        """Fulfill outcomes."""
        outcomes = self.outcomes

        for outcome in outcomes:
            shutil.move(outcome.source, outcome.destination)

        return outcomes

    def __eq__(self, other: object) -> bool:
        """Get equality based on attributes."""
        if not isinstance(other, MoveItem):
            return False

        return other.source == self.source and other.destination == self.destination

    def __hash__(self) -> int:
        """Get hash based on the same attributes as equality."""
        return hash((MoveItem, self.source, self.destination))
