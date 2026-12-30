"""Item."""

import logging
import os
from typing import List, Optional

from cyberfusion.QueueSupport.items import _ItemWithPrivilegeDrop
from cyberfusion.QueueSupport.outcomes import ChmodItemModeChangeOutcome
from cyberfusion.QueueSupport.utilities import get_decimal_permissions

logger = logging.getLogger(__name__)


class ChmodItem(_ItemWithPrivilegeDrop):
    """Represents item."""

    def __init__(
        self,
        *,
        path: str,
        mode: int,
        fulfill_as_user: str | None = None,
        reference: Optional[str] = None,
        hide_outcomes: bool = False,
        fail_silently: bool = False,
        fulfill_in_preview: bool = False,
    ) -> None:
        """Set attributes."""
        self.path = path
        self.mode = mode

        super().__init__(
            fulfill_as_user=fulfill_as_user,
            reference=reference,
            hide_outcomes=hide_outcomes,
            fail_silently=fail_silently,
            fulfill_in_preview=fulfill_in_preview,
        )

    @property
    def outcomes(self) -> List[ChmodItemModeChangeOutcome]:
        """Get outcomes of item."""
        outcomes = []

        if not os.path.exists(self.path):
            outcomes.append(
                ChmodItemModeChangeOutcome(
                    path=self.path, old_mode=None, new_mode=self.mode
                )
            )
        else:
            old_mode = get_decimal_permissions(self.path)
            mode_changed = old_mode != self.mode

            if mode_changed:
                outcomes.append(
                    ChmodItemModeChangeOutcome(
                        path=self.path, old_mode=old_mode, new_mode=self.mode
                    )
                )

        return outcomes

    def _fulfill(self) -> List[ChmodItemModeChangeOutcome]:
        """Fulfill outcomes."""
        outcomes = self.outcomes

        for outcome in outcomes:
            os.chmod(outcome.path, outcome.new_mode)

        return outcomes

    def __eq__(self, other: object) -> bool:
        """Get equality based on attributes."""
        if not isinstance(other, ChmodItem):
            return False

        return other.path == self.path and other.mode == self.mode

    def __hash__(self) -> int:
        """Get hash based on the same attributes as equality."""
        return hash((ChmodItem, self.path, self.mode))
