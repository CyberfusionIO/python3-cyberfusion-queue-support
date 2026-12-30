"""Item."""

import difflib
import logging
import os
import shutil
from typing import List, Optional

from cyberfusion.QueueSupport.items import _ItemWithPrivilegeDrop
from cyberfusion.QueueSupport.outcomes import CopyItemCopyOutcome

logger = logging.getLogger(__name__)


class CopyItem(_ItemWithPrivilegeDrop):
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

    def _get_changed_lines(self) -> Optional[List[str]]:
        """Get differences with destination file.

        Returns None if the changed_lines could not be determined, for example
        if the destination file is encrypted.
        """
        changed_lines = []

        destination_contents = []

        try:
            source_contents = open(self.source).readlines()
        except UnicodeDecodeError:
            return None

        if os.path.isfile(self.destination):
            try:
                destination_contents = open(self.destination).readlines()
            except UnicodeDecodeError:
                return None

        for line in difflib.unified_diff(
            destination_contents,
            source_contents,
            fromfile=self.source,
            tofile=self.destination,
            lineterm="",
            n=0,
        ):
            changed_lines.append(line)

        return changed_lines

    @property
    def outcomes(self) -> List[CopyItemCopyOutcome]:
        """Get outcomes of item."""
        outcomes = []

        changed_lines = self._get_changed_lines()

        if not os.path.exists(self.destination):
            copy = True
        elif changed_lines is None:
            copy = True
        else:
            copy = bool(changed_lines)

        if copy:
            outcomes.append(
                CopyItemCopyOutcome(
                    source=self.source,
                    destination=self.destination,
                    changed_lines=changed_lines,
                )
            )

        return outcomes

    def _fulfill(self) -> List[CopyItemCopyOutcome]:
        """Fulfill outcomes."""
        outcomes = self.outcomes

        for outcome in outcomes:
            shutil.copyfile(outcome.source, outcome.destination)

        return outcomes

    def __eq__(self, other: object) -> bool:
        """Get equality based on attributes."""
        if not isinstance(other, CopyItem):
            return False

        return other.source == self.source and other.destination == self.destination

    def __hash__(self) -> int:
        """Get hash based on the same attributes as equality."""
        return hash((CopyItem, self.source, self.destination))
