from dataclasses import dataclass
from typing import Generator, List
from unittest.mock import Mock, call

import pytest
from faker import Faker
from pytest_mock import MockerFixture

from cyberfusion.QueueSupport.items.chmod import ChmodItem
from tests.stubs import NoopItemWithPrivilegeDrop, NoopOutcome

MODE = 0o755


def test_item_reference(existent_file_path: Generator[str, None, None]) -> None:
    REFERENCE = "test"

    assert (
        ChmodItem(path=existent_file_path, mode=0o755, reference=REFERENCE).reference
        == REFERENCE
    )


# _ItemWithPrivilegeDrop


@dataclass(frozen=True)
class PrivilegeIds:
    original_euid: int
    original_egid: int
    original_groups: List[int]
    fulfill_as_user: str
    fulfill_as_uid: int
    fulfill_as_gid: int


@pytest.fixture
def privilege_ids(faker: Faker) -> PrivilegeIds:
    """Generate IDs. Original (system) and fulfill-as (regular user) ranges don't overlap."""
    return PrivilegeIds(
        original_euid=faker.pyint(),
        original_egid=faker.pyint(),
        original_groups=[
            faker.pyint() for _ in range(faker.pyint(min_value=1, max_value=10))
        ],
        fulfill_as_user=faker.user_name(),
        fulfill_as_uid=faker.pyint(),
        fulfill_as_gid=faker.pyint(),
    )


@pytest.fixture
def privilege_mocks(mocker: MockerFixture, privilege_ids: PrivilegeIds) -> Mock:
    """Mock os and pwd, attached to one parent to track call order across both."""
    os_mock = mocker.patch("cyberfusion.QueueSupport.items.os")

    os_mock.geteuid.return_value = privilege_ids.original_euid
    os_mock.getegid.return_value = privilege_ids.original_egid
    os_mock.getgroups.return_value = privilege_ids.original_groups

    manager = Mock()

    manager.attach_mock(os_mock, "os")
    manager.attach_mock(
        mocker.patch(
            "cyberfusion.QueueSupport.items.pwd.getpwnam",
            return_value=Mock(
                pw_uid=privilege_ids.fulfill_as_uid,
                pw_gid=privilege_ids.fulfill_as_gid,
            ),
        ),
        "getpwnam",
    )

    return manager


def test_item_with_privilege_drop_without_fulfill_as_user_does_not_drop(
    privilege_mocks: Mock,
) -> None:
    item = NoopItemWithPrivilegeDrop()

    assert item.fulfill() == [NoopOutcome()]

    assert privilege_mocks.mock_calls == []


def test_item_with_privilege_drop_fulfill_as_user_drops_and_restores(
    mocker: MockerFixture, privilege_mocks: Mock, privilege_ids: PrivilegeIds
) -> None:
    item = NoopItemWithPrivilegeDrop(fulfill_as_user=privilege_ids.fulfill_as_user)

    privilege_mocks.attach_mock(mocker.spy(item, "_fulfill"), "_fulfill")

    assert item.fulfill() == [NoopOutcome()]

    assert privilege_mocks.mock_calls == [
        call.os.geteuid(),
        call.os.getegid(),
        call.os.getgroups(),
        call.getpwnam(privilege_ids.fulfill_as_user),
        call.os.setgroups([]),
        call.os.setegid(privilege_ids.fulfill_as_gid),
        call.os.seteuid(privilege_ids.fulfill_as_uid),
        call._fulfill(),
        call.os.seteuid(privilege_ids.original_euid),
        call.os.setegid(privilege_ids.original_egid),
        call.os.setgroups(privilege_ids.original_groups),
    ]


def test_item_with_privilege_drop_fulfill_as_user_restores_on_exception(
    mocker: MockerFixture, privilege_mocks: Mock, privilege_ids: PrivilegeIds
) -> None:
    item = NoopItemWithPrivilegeDrop(fulfill_as_user=privilege_ids.fulfill_as_user)

    mocker.patch.object(item, "_fulfill", side_effect=RuntimeError)

    with pytest.raises(RuntimeError):
        item.fulfill()

    assert privilege_mocks.mock_calls[-3:] == [
        call.os.seteuid(privilege_ids.original_euid),
        call.os.setegid(privilege_ids.original_egid),
        call.os.setgroups(privilege_ids.original_groups),
    ]
