"""Item."""

import logging
import os
from pathlib import Path
from typing import List, Optional

from cyberfusion.QueueSupport.items import _ItemWithPrivilegeDrop
from cyberfusion.QueueSupport.outcomes import MkdirItemCreateOutcome

logger = logging.getLogger(__name__)


class MkdirItem(_ItemWithPrivilegeDrop):
    """Represents item."""

    def __init__(
        self,
        *,
        path: str,
        fulfill_as_user: str | None = None,
        reference: Optional[str] = None,
        hide_outcomes: bool = False,
        fail_silently: bool = False,
        fulfill_in_preview: bool = False,
    ) -> None:
        """Set attributes."""
        self.path = path

        super().__init__(
            fulfill_as_user=fulfill_as_user,
            reference=reference,
            hide_outcomes=hide_outcomes,
            fail_silently=fail_silently,
            fulfill_in_preview=fulfill_in_preview,
        )

    @property
    def outcomes(self) -> List[MkdirItemCreateOutcome]:
        """Get outcomes of item."""
        outcomes = []

        path_elements = list(reversed(Path(self.path).parents))
        path_elements.append(Path(self.path))

        for path in path_elements:
            if os.path.isdir(path):
                continue

            outcomes.append(MkdirItemCreateOutcome(path=str(path)))

        return outcomes

    def _fulfill(self) -> List[MkdirItemCreateOutcome]:
        """Fulfill outcomes."""
        outcomes = self.outcomes

        for outcome in outcomes:
            os.mkdir(outcome.path)

        return outcomes

    def __eq__(self, other: object) -> bool:
        """Get equality based on attributes."""
        if not isinstance(other, MkdirItem):
            return False

        return other.path == self.path

    def __hash__(self) -> int:
        """Get hash based on the same attributes as equality."""
        return hash((MkdirItem, self.path))
