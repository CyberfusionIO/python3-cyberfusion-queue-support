import os
from typing import Generator

from pytest_mock import MockerFixture
from sqlalchemy import select
from sqlalchemy.orm import Session

from cyberfusion.QueueSupport import (
    Queue,
    database,
    QueueProcessStatus,
)
from cyberfusion.QueueSupport.items.chmod import ChmodItem
from datetime import datetime

MODE_VALID = 0o600
MODE_INVALID = 204983136789054


def test_init_queue_adds_database_object(
    queue: Queue,
    existent_file_path: Generator[str, None, None],
    database_session: Session,
) -> None:
    queue_objects = database_session.scalars(select(database.Queue)).all()

    assert len(queue_objects) == 1

    assert queue_objects[0].id == queue.queue_database_object.id


def test_queue_add_adds_database_object(
    queue: Queue,
    existent_file_path: Generator[str, None, None],
    database_session: Session,
    mocker: MockerFixture,
) -> None:
    queue._database_session = database_session

    item = ChmodItem(path=existent_file_path, mode=MODE_VALID)

    queue.add(item)

    database_session.commit()

    item_database_objects = database_session.scalars(select(database.QueueItem)).all()

    assert len(item_database_objects) == 1

    assert item_database_objects[0].id
    assert item_database_objects[0].queue_id == queue.queue_database_object.id
    assert item_database_objects[0].type == item.__class__.__name__
    assert item_database_objects[0].reference == item.reference
    assert item_database_objects[0].hide_outcomes == item.hide_outcomes
    assert item_database_objects[0].fail_silently == item.fail_silently
    assert not item_database_objects[0].deduplicated
    assert item_database_objects[0].attributes
    assert item_database_objects[0].traceback is None
    assert item_database_objects[0].fulfilled is False
    assert item_database_objects[0].started_at is None
    assert item_database_objects[0].ended_at is None


def test_queue_add_adds_mapping(
    queue: Queue,
    existent_file_path: Generator[str, None, None],
    database_session: Session,
) -> None:
    queue._database_session = database_session

    item = ChmodItem(path=existent_file_path, mode=MODE_VALID)

    queue.add(item)

    database_session.commit()

    assert len(queue.item_mappings) == 1

    item_database_objects = database_session.scalars(select(database.QueueItem)).all()

    assert len(item_database_objects) == 1

    assert queue.item_mappings[0].item == item
    assert queue.item_mappings[0].database_object.id == item_database_objects[0].id


def test_queue_add_run_duplicate_last(
    queue: Queue, existent_file_path: Generator[str, None, None]
) -> None:
    item_0 = ChmodItem(path=existent_file_path, mode=MODE_VALID)
    item_1 = ChmodItem(path=existent_file_path, mode=MODE_VALID + 1)

    queue.add(item_0)
    queue.add(item_1)

    assert [item_mapping.item for item_mapping in queue.item_mappings] == [
        item_0,
        item_1,
    ]

    queue.add(item_0, run_duplicate_last=True)  # Duplicate

    assert [item_mapping.item for item_mapping in queue.item_mappings] == [
        item_0,
        item_1,
        item_0,
    ]

    assert [
        item_mapping.item
        for item_mapping in queue.item_mappings
        if not item_mapping.database_object.deduplicated
    ] == [
        item_1,
        item_0,
    ]  # item_0 is last

    assert [
        item_mapping.item
        for item_mapping in queue.item_mappings
        if item_mapping.database_object.deduplicated
    ] == [item_0]


def test_queue_add_not_run_duplicate_last(
    queue: Queue, existent_file_path: Generator[str, None, None]
) -> None:
    item_0 = ChmodItem(path=existent_file_path, mode=MODE_VALID)
    item_1 = ChmodItem(path=existent_file_path, mode=MODE_VALID + 1)

    queue.add(item_0)
    queue.add(item_1)

    assert [item_mapping.item for item_mapping in queue.item_mappings] == [
        item_0,
        item_1,
    ]

    queue.add(item_0, run_duplicate_last=False)  # Duplicate

    assert [item_mapping.item for item_mapping in queue.item_mappings] == [
        item_0,
        item_1,
        item_0,
    ]

    assert [
        item_mapping.item
        for item_mapping in queue.item_mappings
        if not item_mapping.database_object.deduplicated
    ] == [
        item_0,
        item_1,
    ]  # item_0 is first

    assert [
        item_mapping.item
        for item_mapping in queue.item_mappings
        if item_mapping.database_object.deduplicated
    ] == [item_0]


def test_queue_process_adds_database_object(
    queue: Queue, database_session: Session
) -> None:
    process, _ = queue.process(preview=False)

    assert process.queue_id == queue.queue_database_object.id
    assert not process.preview
    assert process.status


def test_queue_process_returns_outcomes_when_not_hide_outcomes(
    mocker: MockerFixture,
    existent_file_path: Generator[str, None, None],
    queue: Queue,
) -> None:
    spy_chmod = mocker.spy(os, "chmod")

    queue.add(ChmodItem(path=existent_file_path, mode=MODE_VALID, hide_outcomes=False))

    process, outcomes = queue.process(preview=False)

    assert outcomes

    spy_chmod.assert_called_once_with(existent_file_path, MODE_VALID)


def test_queue_process_not_returns_outcomes_when_hide_outcomes(
    mocker: MockerFixture,
    existent_file_path: Generator[str, None, None],
    queue: Queue,
) -> None:
    spy_chmod = mocker.spy(os, "chmod")

    queue.add(ChmodItem(path=existent_file_path, mode=MODE_VALID, hide_outcomes=True))

    process, outcomes = queue.process(preview=False)

    assert not outcomes

    spy_chmod.assert_called_once_with(existent_file_path, MODE_VALID)


def test_queue_process_preview_returns_outcomes_when_not_hide_outcomes(
    existent_file_path: Generator[str, None, None],
    queue: Queue,
) -> None:
    queue.add(ChmodItem(path=existent_file_path, mode=MODE_VALID, hide_outcomes=False))

    process, outcomes = queue.process(preview=True)

    assert outcomes


def test_queue_preview_not_returns_outcomes_when_hide_outcomes(
    existent_file_path: Generator[str, None, None],
    queue: Queue,
) -> None:
    queue.add(ChmodItem(path=existent_file_path, mode=MODE_VALID, hide_outcomes=True))

    process, outcomes = queue.process(preview=True)

    assert not outcomes


def test_queue_process_not_returns_outcomes_deduplicated(
    queue: Queue,
    existent_file_path: Generator[str, None, None],
    database_session: Session,
) -> None:
    item_0_deduplicated = ChmodItem(
        reference="deduplicated", path=existent_file_path, mode=MODE_VALID
    )
    item_0 = ChmodItem(
        reference="not_deduplicated", path=existent_file_path, mode=MODE_VALID
    )

    queue.add(item_0_deduplicated)
    queue.add(item_0, run_duplicate_last=True)

    queue.process(preview=False)

    outcome_database_objects = database_session.scalars(
        select(database.QueueItemOutcome)
    ).all()

    assert (
        len(
            [
                outcome_database_object
                for outcome_database_object in outcome_database_objects
                if outcome_database_object.queue_item.reference != item_0.reference
            ]
        )
        == 0
    )


def test_queue_process_not_preview_fulfills(
    existent_file_path: Generator[str, None, None],
    mocker: MockerFixture,
    queue: Queue,
) -> None:
    queue.add(ChmodItem(path=existent_file_path, mode=MODE_VALID))

    spy_fulfill = mocker.spy(queue.item_mappings[0].item.__class__, "fulfill")

    queue.process(preview=False)

    spy_fulfill.assert_called_once_with(mocker.ANY)


def test_queue_process_preview_not_fulfills(
    existent_file_path: Generator[str, None, None],
    mocker: MockerFixture,
    queue: Queue,
) -> None:
    queue.add(ChmodItem(path=existent_file_path, mode=MODE_VALID))

    spy_fulfill = mocker.spy(queue.item_mappings[0].item.__class__, "fulfill")

    queue.process(preview=True)

    spy_fulfill.assert_not_called()


def test_queue_process_preview_fulfills_when_fulfill_in_preview(
    existent_file_path: Generator[str, None, None],
    mocker: MockerFixture,
    queue: Queue,
) -> None:
    queue.add(
        ChmodItem(path=existent_file_path, mode=MODE_VALID, fulfill_in_preview=True)
    )

    spy_fulfill = mocker.spy(queue.item_mappings[0].item.__class__, "fulfill")

    queue.process(preview=True)

    spy_fulfill.assert_called_once_with(mocker.ANY)


def test_queue_process_adds_outcomes_database_object(
    queue: Queue,
    existent_file_path: Generator[str, None, None],
    database_session: Session,
) -> None:
    item = ChmodItem(path=existent_file_path, mode=MODE_VALID)

    queue.add(item)

    process, outcomes = queue.process(preview=False)

    outcome_database_objects = database_session.scalars(
        select(database.QueueItemOutcome)
    ).all()

    assert len(outcome_database_objects) == 1

    assert (
        outcome_database_objects[0].queue_item_id
        == queue.item_mappings[0].database_object.id
    )
    assert outcome_database_objects[0].queue_process_id
    assert outcome_database_objects[0].queue_process
    assert outcome_database_objects[0].type == outcomes[0].__class__.__name__
    assert outcome_database_objects[0].attributes
    assert outcome_database_objects[0].string == str(outcomes[0])


def test_queue_process_fatal(
    database_session: Session,
    existent_file_path: Generator[str, None, None],
    queue: Queue,
) -> None:
    item = ChmodItem(path=existent_file_path, mode=MODE_INVALID)

    queue.add(item)

    process, _ = queue.process(preview=False)

    assert process.status == QueueProcessStatus.FATAL


def test_queue_process_warning(
    database_session: Session,
    existent_file_path: Generator[str, None, None],
    queue: Queue,
) -> None:
    item = ChmodItem(path=existent_file_path, mode=MODE_INVALID, fail_silently=True)

    queue.add(item)

    process, _ = queue.process(preview=False)

    assert process.status == QueueProcessStatus.WARNING


def test_queue_process_success(
    database_session: Session,
    existent_file_path: Generator[str, None, None],
    queue: Queue,
) -> None:
    item = ChmodItem(path=existent_file_path, mode=MODE_VALID)

    queue.add(item)

    process, _ = queue.process(preview=False)

    assert process.status == QueueProcessStatus.SUCCESS


def test_queue_process_started_at(
    database_session: Session,
    existent_file_path: Generator[str, None, None],
    queue: Queue,
) -> None:
    item = ChmodItem(path=existent_file_path, mode=MODE_INVALID)

    queue.add(item)

    queue.process(preview=False)

    item_database_objects = database_session.scalars(select(database.QueueItem)).all()

    assert len(item_database_objects) == 1

    assert item_database_objects[0].started_at < datetime.now()


def test_queue_process_ended_at(
    database_session: Session,
    existent_file_path: Generator[str, None, None],
    queue: Queue,
) -> None:
    item = ChmodItem(path=existent_file_path, mode=MODE_INVALID)

    queue.add(item)

    queue.process(preview=False)

    item_database_objects = database_session.scalars(select(database.QueueItem)).all()

    assert len(item_database_objects) == 1

    assert item_database_objects[0].ended_at > item_database_objects[0].started_at


def test_queue_process_traceback(
    database_session: Session,
    existent_file_path: Generator[str, None, None],
    queue: Queue,
) -> None:
    item = ChmodItem(path=existent_file_path, mode=MODE_INVALID)

    queue.add(item)

    queue.process(preview=False)

    item_database_objects = database_session.scalars(select(database.QueueItem)).all()

    assert len(item_database_objects) == 1

    assert "Traceback (most recent call last):" in item_database_objects[0].traceback


def test_queue_process_fulfilled_when_fulfill_succeeds(
    database_session: Session,
    existent_file_path: Generator[str, None, None],
    queue: Queue,
) -> None:
    item = ChmodItem(path=existent_file_path, mode=MODE_VALID)

    queue.add(item)

    queue.process(preview=False)

    item_database_objects = database_session.scalars(select(database.QueueItem)).all()

    assert len(item_database_objects) == 1

    assert item_database_objects[0].fulfilled is True


def test_queue_process_not_fulfilled_when_fulfill_fails(
    database_session: Session,
    existent_file_path: Generator[str, None, None],
    queue: Queue,
) -> None:
    item = ChmodItem(path=existent_file_path, mode=MODE_INVALID)

    queue.add(item)

    queue.process(preview=False)

    item_database_objects = database_session.scalars(select(database.QueueItem)).all()

    assert len(item_database_objects) == 1

    assert item_database_objects[0].fulfilled is False


def test_queue_process_not_fulfilled_when_skipped_after_fatal(
    database_session: Session,
    existent_file_path: Generator[str, None, None],
    queue: Queue,
) -> None:
    """Test that when item A fails (fail_silently=False), item B's fulfilled remains False."""
    item_1 = ChmodItem(
        path=existent_file_path,
        mode=MODE_INVALID,
        fail_silently=False,
    )

    item_2 = ChmodItem(
        path=existent_file_path,
        mode=MODE_VALID,
    )

    queue.add(item_1)
    queue.add(item_2)

    queue.process(preview=False)

    item_database_objects = database_session.scalars(select(database.QueueItem)).all()

    assert len(item_database_objects) == 2

    assert item_database_objects[0].fulfilled is False
    assert item_database_objects[1].fulfilled is False


def test_queue_process_no_fulfill_after_traceback_true(
    mocker: MockerFixture,
    database_session: Session,
    existent_file_path: Generator[str, None, None],
    queue: Queue,
) -> None:
    """Test that when an item with `fail_silently=True` has a traceback (i.e. fulfilling failed), other items are fulfilled."""
    item_1 = ChmodItem(path=existent_file_path, mode=MODE_INVALID, fail_silently=True)

    item_2 = item_1.__class__(
        path=existent_file_path,
        mode=MODE_VALID,
    )

    spy_fulfill = mocker.spy(item_1.__class__, "fulfill")

    queue.add(item_1)
    queue.add(item_2)

    queue.process(preview=False)

    item_database_objects = database_session.scalars(select(database.QueueItem)).all()

    assert len(item_database_objects) == 2

    assert "Traceback (most recent call last):" in item_database_objects[0].traceback

    assert spy_fulfill.call_count == 2


def test_queue_process_no_fulfill_after_traceback_false(
    mocker: MockerFixture,
    database_session: Session,
    existent_file_path: Generator[str, None, None],
    queue: Queue,
) -> None:
    """Test that when an item with `fail_silently=False` has a traceback (i.e. fulfilling failed), other items are not fulfilled."""
    item_1 = ChmodItem(
        path=existent_file_path,
        mode=MODE_INVALID,
        fail_silently=False,
    )

    item_2 = item_1.__class__(
        path=existent_file_path,
        mode=MODE_VALID,
    )

    spy_fulfill = mocker.spy(item_1.__class__, "fulfill")

    queue.add(item_1)
    queue.add(item_2)

    queue.process(preview=False)

    item_database_objects = database_session.scalars(select(database.QueueItem)).all()

    assert len(item_database_objects) == 2

    assert "Traceback (most recent call last):" in item_database_objects[0].traceback

    spy_fulfill.assert_called_once()


def test_queue_add_run_duplicate_last_after_not_run_duplicate_last(
    queue: Queue, existent_file_path: Generator[str, None, None]
) -> None:
    """Adding with run_duplicate_last must deduplicate every equal item added before.

    Including items that were added before an item that was added with
    run_duplicate_last=False, which doesn't deduplicate the items before it.
    """
    item = ChmodItem(path=existent_file_path, mode=MODE_VALID)

    queue.add(item)
    queue.add(item, run_duplicate_last=False)  # Deduplicates itself, not the first
    queue.add(item, run_duplicate_last=True)  # Deduplicates both items before it

    assert [
        item_mapping.database_object.deduplicated
        for item_mapping in queue.item_mappings
    ] == [True, True, False]


def test_queue_add_does_not_compare_item_to_every_item_added_before(
    queue: Queue,
    existent_file_path: Generator[str, None, None],
    mocker: MockerFixture,
) -> None:
    """Deduplication must not compare the item to every item added before it.

    Doing so takes an amount of comparisons that grows with the square of the amount
    of items, which makes adding many items take minutes instead of seconds.
    """
    amount_of_comparisons = 0
    original_equal = ChmodItem.__eq__

    def counting_equal(self: ChmodItem, other: object) -> bool:
        nonlocal amount_of_comparisons

        amount_of_comparisons += 1

        return original_equal(self, other)

    mocker.patch.object(ChmodItem, "__eq__", counting_equal)

    AMOUNT_OF_ITEMS = 200

    for index in range(AMOUNT_OF_ITEMS):
        queue.add(ChmodItem(path=existent_file_path + str(index), mode=MODE_VALID))

    # Comparing to every item added before would take 19.900 comparisons. Items are
    # looked up instead, which only compares when two items happen to get the same
    # hash.

    assert amount_of_comparisons < AMOUNT_OF_ITEMS
