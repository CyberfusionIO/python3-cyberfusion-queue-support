"""Item."""

import logging
from typing import List, Optional

from cyberfusion.QueueSupport.items import _Item
from cyberfusion.QueueSupport.outcomes import (
    SystemdTmpFilesCreateItemCreateOutcome,
)
from cyberfusion.SystemdSupport.tmp_files import TmpFileConfigurationFile

logger = logging.getLogger(__name__)


class SystemdTmpFilesCreateItem(_Item):
    """Represents item."""

    def __init__(
        self,
        *,
        path: str,
        reference: Optional[str] = None,
        hide_outcomes: bool = False,
        fail_silently: bool = False,
        fulfill_in_preview: bool = False,
    ) -> None:
        """Set attributes."""
        self.path = path

        super().__init__(
            reference=reference,
            hide_outcomes=hide_outcomes,
            fail_silently=fail_silently,
            fulfill_in_preview=fulfill_in_preview,
        )

    @property
    def outcomes(self) -> List[SystemdTmpFilesCreateItemCreateOutcome]:
        """Get outcomes of item."""
        outcomes = []

        outcomes.append(SystemdTmpFilesCreateItemCreateOutcome(path=self.path))

        return outcomes

    def _fulfill(self) -> List[SystemdTmpFilesCreateItemCreateOutcome]:
        """Fulfill outcomes."""
        outcomes = self.outcomes

        for outcome in outcomes:
            TmpFileConfigurationFile(outcome.path).create()

        return outcomes

    def __eq__(self, other: object) -> bool:
        """Get equality based on attributes."""
        if not isinstance(other, SystemdTmpFilesCreateItem):
            return False

        return other.path == self.path

    def __hash__(self) -> int:
        """Get hash based on the same attributes as equality."""
        return hash((SystemdTmpFilesCreateItem, self.path))
