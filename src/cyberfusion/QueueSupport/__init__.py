"""Classes for queue."""

import logging
from dataclasses import dataclass
from typing import Dict, List
import traceback

from cyberfusion.QueueSupport.database import (
    Queue as QueueModel,
    QueueItem,
    make_database_session,
    QueueItemOutcome,
    QueueProcess,
)
from cyberfusion.QueueSupport.enums import QueueProcessStatus

from cyberfusion.QueueSupport.interfaces import OutcomeInterface
from cyberfusion.QueueSupport.items import _Item
from datetime import datetime, UTC

logger = logging.getLogger(__name__)


@dataclass
class QueueItemMapping:
    """Queue item mapping."""

    item: _Item
    database_object: QueueItem


class Queue:
    """Represents queue."""

    def __init__(self) -> None:
        """Set attributes."""
        self.item_mappings: List[QueueItemMapping] = []

        # Items that were added before, looked up by item. Without this, every add
        # compares the item against every item added before it, which takes an
        # amount of comparisons that grows with the square of the amount of items:
        # adding 16.000 items takes 128.000.000 comparisons, adding twice as many
        # takes four times as many. Looking the item up instead takes the same
        # amount of time no matter how many items were added before.
        #
        # An item maps to the database objects of equal items that aren't
        # deduplicated yet. Deduplicated objects are removed, so that they aren't
        # walked again: without that, an item that is added many times walks all
        # its equal items every time, which is quadratic again. An item that maps
        # to no objects therefore means equal items were added, but all of them
        # are deduplicated already.
        self._not_deduplicated_database_objects: Dict[_Item, List[QueueItem]] = {}

        self._database_session = make_database_session()

        object_ = QueueModel()

        self._database_session.add(object_)
        self._database_session.commit()

        self.queue_database_object = object_

    def add(self, item: _Item, *, run_duplicate_last: bool = True) -> None:
        """Add item to queue."""
        deduplicated = False

        not_deduplicated_database_objects = self._not_deduplicated_database_objects.get(
            item
        )

        if not_deduplicated_database_objects is not None:  # Equal item was added before
            if run_duplicate_last:
                for database_object in not_deduplicated_database_objects:
                    database_object.deduplicated = True

                not_deduplicated_database_objects.clear()
            else:
                deduplicated = True
        else:
            not_deduplicated_database_objects = self._not_deduplicated_database_objects[
                item
            ] = []

        object_ = QueueItem(
            queue=self.queue_database_object,
            type=item.__class__.__name__,
            reference=item.reference,
            hide_outcomes=item.hide_outcomes,
            fail_silently=item.fail_silently,
            deduplicated=deduplicated,
            attributes=item,
            traceback=None,
            fulfilled=False,
            started_at=None,
            ended_at=None,
        )

        if not deduplicated:
            not_deduplicated_database_objects.append(object_)

        self._database_session.add(object_)

        self.item_mappings.append(QueueItemMapping(item, object_))

    def process(self, preview: bool) -> tuple[QueueProcess, list[OutcomeInterface]]:
        """Process items."""
        logger.debug("Processing items")

        process_object = QueueProcess(
            queue_id=self.queue_database_object.id, preview=preview, status=None
        )

        self._database_session.add(process_object)

        outcomes = []

        for item_mapping in [
            item_mapping
            for item_mapping in self.item_mappings
            if not item_mapping.database_object.deduplicated
        ]:
            started_at = datetime.now(UTC)

            item_mapping.database_object.started_at = started_at

            logger.debug(
                "Processing item with ID '%s'", item_mapping.database_object.id
            )

            item_outcomes = []

            if preview and not item_mapping.item.fulfill_in_preview:
                if not item_mapping.item.hide_outcomes:
                    item_outcomes.extend(item_mapping.item.outcomes)
            else:
                try:
                    logger.debug(
                        "Fulfilling item with ID '%s'", item_mapping.database_object.id
                    )

                    if item_mapping.item.hide_outcomes:
                        item_mapping.item.fulfill()
                    else:
                        item_outcomes.extend(item_mapping.item.fulfill())

                    item_mapping.database_object.fulfilled = True

                    logger.debug(
                        "Fulfilled item with ID '%s'", item_mapping.database_object.id
                    )
                except Exception as e:
                    logger.exception(e)

                    item_mapping.database_object.traceback = traceback.format_exc()

                    if item_mapping.database_object.fail_silently:
                        process_object.status = QueueProcessStatus.WARNING
                    else:
                        process_object.status = QueueProcessStatus.FATAL

                        break
                finally:
                    ended_at = datetime.now(UTC)

                    item_mapping.database_object.ended_at = ended_at

                    self._database_session.add(item_mapping.database_object)

            outcomes.extend(item_outcomes)

            for outcome in item_outcomes:
                self._database_session.add(
                    QueueItemOutcome(
                        queue_item=item_mapping.database_object,
                        queue_process=process_object,
                        type=outcome.__class__.__name__,
                        attributes=outcome,
                        string=str(outcome),
                    )
                )

            logger.debug("Processed item with ID '%s'", item_mapping.database_object.id)

        logger.debug("Processed items")

        if not process_object.status:
            process_object.status = QueueProcessStatus.SUCCESS

        self._database_session.add(process_object)

        self._database_session.commit()

        return process_object, outcomes
