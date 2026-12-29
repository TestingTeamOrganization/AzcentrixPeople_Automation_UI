from playwright.sync_api import expect

from pageobject.organization_masters.base_master_page import BaseMasterPage


class Grades(BaseMasterPage):
    """Grades / Bands screen: common fields + Effective to + Band and Level (no short name)."""

    LABEL = "grade"
    HAS_EFFECTIVE_TO = True

    def fill_grade(self, data):
        """Same method name the tests already call. Returns (code, name)."""
        return self.create(data)

    def fill_extra_fields(self, data):
        self._fill(self.dialog.get_by_role("textbox", name="Band", exact=True), data["band"])
        self._fill(self.dialog.get_by_role("spinbutton", name="Level / rank", exact=True), data["level"])

    def verify_extra_columns(self, row, data):
        expect(row.locator('td[data-label="Band"]')).to_have_text(str(data["band"]))
        expect(row.locator('td[data-label="Level"]')).to_have_text(str(data["level"]))