import json
from pathlib import Path

import pytest

from pageobject.navigation.navigation_page import NavigationPage
from pageobject.organization_structure.positions.positions_page import Positions


POSITIONS_CREATE_FILE = (
    Path(__file__).resolve().parents[2]
    / "data"
    / "organization_structure_data"
    / "positions_create.json"
)


def _load_positions_create():
    with POSITIONS_CREATE_FILE.open("r", encoding="utf-8") as data_file:
        return json.load(data_file)["positions"]


POSITIONS_CREATE = _load_positions_create()


@pytest.mark.smoke
@pytest.mark.regression
@pytest.mark.parametrize(
    "data",
    POSITIONS_CREATE,
    ids=[entry["id"] for entry in POSITIONS_CREATE],
)
def test_create_position_flow(
    shared_browser_instance,
    data,
):
    page = shared_browser_instance
    NavigationPage(page).positions()

    Positions(page).position_creation_validation(data)
