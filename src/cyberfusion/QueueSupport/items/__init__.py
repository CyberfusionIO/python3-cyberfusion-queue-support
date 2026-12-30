"""Items."""

import logging
import os
import pwd
from abc import ABC
from typing import Optional, List

from cyberfusion.QueueSupport.interfaces import ItemInterface, OutcomeInterface

logger = logging.getLogger(__name__)


class _Item(ItemInterface, ABC):
    """Represents base item."""

    def __init__(
        self,
        *,
        reference: Optional[str] = None,
        hide_outcomes: bool = False,
        fail_silently: bool = False,
        fulfill_in_preview: bool = False,
    ) -> None:
        """Set attributes."""
        self._reference = reference
        self._hide_outcomes = hide_outcomes
        self._fail_silently = fail_silently
        self._fulfill_in_preview = fulfill_in_preview

    @property
    def hide_outcomes(self) -> bool:
        """Get if outcomes should be hidden."""
        return self._hide_outcomes

    @property
    def fail_silently(self) -> bool:
        """Get if queue process should be stopped on exception."""
        return self._fail_silently

    @property
    def fulfill_in_preview(self) -> bool:
        """Get if item should be fulfilled even in preview mode."""
        return self._fulfill_in_preview

    @property
    def reference(self) -> Optional[str]:
        """Get free-form reference, for users' own administrations."""
        return self._reference

    def fulfill(self) -> List[OutcomeInterface]:
        """Fulfill outcomes."""
        return self._fulfill()


class _ItemWithPrivilegeDrop(_Item):
    """Represents base item."""

    def __init__(
        self,
        *,
        fulfill_as_user: str | None = None,
        reference: Optional[str] = None,
        hide_outcomes: bool = False,
        fail_silently: bool = False,
        fulfill_in_preview: bool = False,
    ) -> None:
        """Set attributes."""
        self._fulfill_as_user = fulfill_as_user

        super().__init__(
            reference=reference,
            hide_outcomes=hide_outcomes,
            fail_silently=fail_silently,
            fulfill_in_preview=fulfill_in_preview,
        )

    def fulfill(self) -> List[OutcomeInterface]:
        """Fulfill outcomes."""
        if self._fulfill_as_user is not None:
            original_euid = os.geteuid()
            original_egid = os.getegid()
            original_groups = os.getgroups()

            entry = pwd.getpwnam(self._fulfill_as_user)

            os.setgroups([])
            os.setegid(entry.pw_gid)
            os.seteuid(entry.pw_uid)

            try:
                outcomes = super().fulfill()
            finally:
                os.seteuid(original_euid)
                os.setegid(original_egid)
                os.setgroups(original_groups)
        else:
            outcomes = super().fulfill()

        return outcomes
