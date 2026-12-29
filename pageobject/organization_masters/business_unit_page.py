import re
from datetime import datetime

from playwright.sync_api import expect

from pageobject.organization_masters.base_master_page import BaseMasterPage


class BusinessUnits(BaseMasterPage):
    """Business Units screen. Shared create flow lives in BaseMasterPage."""

    LABEL = "business unit"
    SHORT_NAME_COLUMN = False     # short name is shown with the name/code in the Business unit cell
    REQUIRED_FIELDS = (("textbox", "Name"), ("combobox", "Legal entity"))

    def fill_business_unit(self, data):
        """Same method name the tests already call. Returns (code, name)."""
        return self.create(data)

    def fill_extra_fields(self, data):
        # Legal entity is an option such as "L001 - AED"
        self._select_label(
            self.dialog.get_by_role("combobox", name="Legal entity", exact=True), data["legal_entity"])

    def verify_extra_columns(self, row, data):
        # The list shows the entity name, while the title and data carry the entity code.
        legal_entity = row.locator('td[data-label="Legal entity"]')
        entity_code = data["legal_entity"].split(" - ", 1)[0]
        expect(legal_entity).to_have_attribute("title", re.compile(rf"^{re.escape(entity_code)} - "))

        # Effective from = today. The app shows "28 Dec 2026"; the older screen showed "Dec 28, 2026".
        # Both are accepted, and the day has no leading zero.
        today = datetime.now()
        day, month, year = today.day, f"{today:%b}", today.year
        expect(row.locator('td[data-label="Effective"]')).to_have_text(
            re.compile(rf"^({day} {month} {year}|{month} {day}, {year})"))

        # A new record is Active
        expect(row.locator('td[data-label="Status"]')).to_have_text("Active")