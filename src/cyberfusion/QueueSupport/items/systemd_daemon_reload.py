"""Item."""

import logging
from typing import List

from cyberfusion.SystemdSupport.manager import SystemdManager

from cyberfusion.QueueSupport.items import _Item
from cyberfusion.QueueSupport.outcomes import (
    SystemdDaemonReloadItemReloadOutcome,
)

logger = logging.getLogger(__name__)


class SystemdDaemonReloadItem(_Item):
    """Represents item."""

    @property
    def outcomes(self) -> List[SystemdDaemonReloadItemReloadOutcome]:
        """Get outcomes of item."""
        outcomes = []

        outcomes.append(SystemdDaemonReloadItemReloadOutcome())

        return outcomes

    def _fulfill(self) -> List[SystemdDaemonReloadItemReloadOutcome]:
        """Fulfill outcomes."""
        outcomes = self.outcomes

        for _ in outcomes:
            SystemdManager.daemon_reload()

        return outcomes

    def __eq__(self, other: object) -> bool:
        """Get equality based on attributes."""
        if not isinstance(other, SystemdDaemonReloadItem):
            return False

        return True

    def __hash__(self) -> int:
        """Get hash based on the same attributes as equality."""
        return hash(SystemdDaemonReloadItem)
