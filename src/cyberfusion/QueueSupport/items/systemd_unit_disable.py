"""Item."""

import logging
from typing import List, Optional

from cyberfusion.QueueSupport.items import _Item
from cyberfusion.QueueSupport.outcomes import (
    SystemdUnitDisableItemDisableOutcome,
)
from cyberfusion.SystemdSupport.units import Unit

logger = logging.getLogger(__name__)


class SystemdUnitDisableItem(_Item):
    """Represents item."""

    def __init__(
        self,
        *,
        name: str,
        reference: Optional[str] = None,
        hide_outcomes: bool = False,
        fail_silently: bool = False,
        fulfill_in_preview: bool = False,
    ) -> None:
        """Set attributes."""
        self.name = name

        super().__init__(
            reference=reference,
            hide_outcomes=hide_outcomes,
            fail_silently=fail_silently,
            fulfill_in_preview=fulfill_in_preview,
        )

        self.unit = Unit(self.name)

    @property
    def outcomes(self) -> List[SystemdUnitDisableItemDisableOutcome]:
        """Get outcomes of item."""
        outcomes = []

        if self.unit.is_enabled:
            outcomes.append(SystemdUnitDisableItemDisableOutcome(unit=self.unit))

        return outcomes

    def _fulfill(self) -> List[SystemdUnitDisableItemDisableOutcome]:
        """Fulfill outcomes."""
        outcomes = self.outcomes

        for outcome in outcomes:
            outcome.unit.disable()

        return outcomes

    def __eq__(self, other: object) -> bool:
        """Get equality based on attributes."""
        if not isinstance(other, SystemdUnitDisableItem):
            return False

        return other.name == self.name

    def __hash__(self) -> int:
        """Get hash based on the same attributes as equality."""
        return hash((SystemdUnitDisableItem, self.name))
