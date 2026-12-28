import re

from playwright.sync_api import expect

from pageobject.organization_masters.base_master_page import BaseMasterPage


class CostCenters(BaseMasterPage):
    """Cost Centers screen: common fields + Effective to + Legal entity and External reference."""

    LABEL = "cost center"
    HAS_EFFECTIVE_TO = True
    REQUIRED_FIELDS = (("textbox", "Name"), ("combobox", "Legal entity"))

    def fill_cost_center(self, data):
        """Same method name the tests already call. Returns (code, name)."""
        return self.create(data)

    def fill_extra_fields(self, data):
        self._select_label(
            self.dialog.get_by_role("combobox", name="Legal entity", exact=True), data["legal_entity"])
        self._fill(
            self.dialog.get_by_role("textbox", name="External / ERP reference", exact=True),
            data["external_reference"])

    def verify_extra_columns(self, row, data):
        entity_code = data["legal_entity"].split(" - ", 1)[0]
        expect(row.locator('td[data-label="Legal entity"]')).to_have_attribute(
            "title", re.compile(rf"^{re.escape(entity_code)} - "))
        expect(row.locator('td[data-label="External reference"]')).to_have_text(
            str(data["external_reference"]))