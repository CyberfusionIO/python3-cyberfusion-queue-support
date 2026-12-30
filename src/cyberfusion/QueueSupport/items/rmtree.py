"""Item."""

import logging
import os
import shutil
from pathlib import Path
from typing import List, Optional

from cyberfusion.QueueSupport.items import _ItemWithPrivilegeDrop
from cyberfusion.QueueSupport.outcomes import RmTreeItemRemoveOutcome

logger = logging.getLogger(__name__)


class RmTreeItem(_ItemWithPrivilegeDrop):
    """Represents item."""

    def __init__(
        self,
        *,
        path: str,
        min_depth: int,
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

        if not os.path.isabs(path):
            raise ValueError("Path must be absolute")

        if min_depth < 1:
            raise ValueError("min_depth must be greater than 0")

        depth = len(Path(os.path.normpath(path)).parents)

        if depth < min_depth:
            raise ValueError(f"Path doesn't have enough depth: {depth} < {min_depth}")

    @property
    def outcomes(self) -> List[RmTreeItemRemoveOutcome]:
        """Get outcomes of calling self.fulfill."""
        outcomes = []

        if os.path.exists(self.path):
            outcomes.append(
                RmTreeItemRemoveOutcome(
                    path=self.path,
                )
            )

        return outcomes

    def _fulfill(self) -> List[RmTreeItemRemoveOutcome]:
        """Fulfill outcomes."""
        outcomes = self.outcomes

        for outcome in outcomes:
            shutil.rmtree(outcome.path)

        return outcomes

    def __eq__(self, other: object) -> bool:
        """Get equality based on attributes."""
        if not isinstance(other, RmTreeItem):
            return False

        return other.path == self.path

    def __hash__(self) -> int:
        """Get hash based on the same attributes as equality."""
        return hash((RmTreeItem, self.path))
