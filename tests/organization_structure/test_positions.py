import json
from pathlib import Path

import pytest

from pageobject.login import LoginPage
from pageobject.navigation.navigation_page import NavigationPage
from pageobject.organization_structure.positions.positions_page import Positions

# data/organization_structure_data/positions.json - one parametrized run per entry under "positions"
POSITIONS_FILE = Path(__file__).resolve().parents[2] / "data" / "organization_structure_data" / "positions.json"


def _load_positions():
    with open(POSITIONS_FILE, "r", encoding="utf-8-sig") as f:
        return json.load(f)["positions"]


POSITIONS = _load_positions()


@pytest.mark.smoke
@pytest.mark.regression
@pytest.mark.parametrize("data", POSITIONS, ids=[entry["id"] for entry in POSITIONS])
def test_create_positions(browserInstance, admin_one, data):

    # Step 1 - Login (admin_one from .env)
    login = LoginPage(browserInstance)
    login.signIn(admin_one.credentials.company_code, admin_one.credentials.username, admin_one.credentials.password)

    # Step 2 - Navigate: Organization > Organization Structure > Positions
    NavigationPage(browserInstance).positions()

    # Step 3 - Open Add position, fill this entry's data and check the required-field alerts
    Positions(browserInstance).fill_position(data)