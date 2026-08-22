import importlib
import inspect
import pkgutil
from typing import Generator

from cyberfusion.QueueSupport import items
from cyberfusion.QueueSupport.items import _Item
from cyberfusion.QueueSupport.items.chmod import ChmodItem

MODE = 0o755


def test_item_reference(existent_file_path: Generator[str, None, None]) -> None:
    REFERENCE = "test"

    assert (
        ChmodItem(path=existent_file_path, mode=0o755, reference=REFERENCE).reference
        == REFERENCE
    )


def test_items_define_hash() -> None:
    """Every item must define __hash__ next to __eq__.

    Defining __eq__ without __hash__ sets __hash__ to None, which makes the item
    unhashable. Queue deduplicates items by looking them up, so such an item would
    raise when it is added.
    """
    for module_info in pkgutil.iter_modules(items.__path__):
        module = importlib.import_module(f"{items.__name__}.{module_info.name}")

        for _, class_ in inspect.getmembers(module, inspect.isclass):
            if not issubclass(class_, _Item) or inspect.isabstract(class_):
                continue

            if class_.__module__ != module.__name__:  # Imported, not defined here
                continue

            assert "__hash__" in class_.__dict__, class_.__name__
            assert class_.__hash__ is not None, class_.__name__
