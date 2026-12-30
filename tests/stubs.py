from typing import List

from cyberfusion.QueueSupport import OutcomeInterface
from cyberfusion.QueueSupport.items import _Item, _ItemWithPrivilegeDrop


class NoopOutcome(OutcomeInterface):
    def __str__(self) -> str:
        return "NOOP"

    def __eq__(self, other: object) -> bool:
        """Get equality based on attributes."""
        if not isinstance(other, NoopOutcome):
            return False

        return True


class NoopItem(_Item):
    @property
    def outcomes(self) -> List[NoopOutcome]:
        """Get outcomes of item."""
        return [NoopOutcome()]

    def _fulfill(self) -> List[NoopOutcome]:
        """Fulfill outcomes."""
        return self.outcomes

    def __eq__(self, other: object) -> bool:
        """Get equality based on attributes."""
        if not isinstance(other, NoopItem):
            return False

        return True

    def __hash__(self) -> int:
        """Get hash based on the same attributes as equality."""
        return hash(NoopItem)


class NoopItemWithPrivilegeDrop(_ItemWithPrivilegeDrop):
    @property
    def outcomes(self) -> List[NoopOutcome]:
        """Get outcomes of item."""
        return [NoopOutcome()]

    def _fulfill(self) -> List[NoopOutcome]:
        """Fulfill outcomes."""
        return self.outcomes

    def __eq__(self, other: object) -> bool:
        """Get equality based on attributes."""
        if not isinstance(other, NoopItemWithPrivilegeDrop):
            return False

        return other._fulfill_as_user == self._fulfill_as_user

    def __hash__(self) -> int:
        """Get hash based on the same attributes as equality."""
        return hash((NoopItemWithPrivilegeDrop, self._fulfill_as_user))
