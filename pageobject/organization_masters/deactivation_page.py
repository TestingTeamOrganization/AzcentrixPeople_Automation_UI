import re

from playwright.sync_api import Page, expect
from pageobject.list_search import ListSearch


class MasterDeactivation:
    """Deactivate a record of any Organization Master screen (the trash icon in its list row).

    Used on a master's list page. Flow: find the row -> check its status -> open the
    "Deactivate <code>" dialog -> (optionally see it refuse because of mappings) -> deactivate -> check the toast.
    """

    def __init__(self, page: Page):
        self.page = page
        self.toast = page.locator(".toaster .toast__text")
        # Shared list search (works for both search designs)
        self.list_search = ListSearch(page)
        self.dialog = None          # set by open_dialog()
        self.code = None

    # ------------------------------------------------------------------
    # List row
    # ------------------------------------------------------------------

    def find_row(self, record_code):
        """Search the list by the record's unique code and return its row."""
        self.list_search.search(record_code)
        row = self.page.get_by_role("row").filter(
            has_text=record_code)
        expect(row).to_be_visible()
        return row

    def assert_status(self, record_code, status):
        """The Status column of the record's row is exactly "Active" or "Inactive"."""
        expect(self.find_row(record_code).locator('td[data-label="Status"]')).to_have_text(status)

    # ------------------------------------------------------------------
    # Deactivate dialog
    # ------------------------------------------------------------------

    def open_dialog(self, record_code):
        """Click the row's Deactivate icon and check the dialog is about this record."""
        self.code = record_code
        self.find_row(record_code).get_by_role("button", name=f"Deactivate {record_code}", exact=True).click()

        # The dialog is named after its title: "Deactivate <code>"
        self.dialog = self.page.get_by_role("dialog", name=f"Deactivate {record_code}").last
        expect(self.dialog).to_be_visible()
        expect(self.dialog.get_by_role("heading", name=f"Deactivate {record_code}")).to_be_visible()

    def _enter_reason_and_confirm(self, reason):
        """Reason is required; then press the red Deactivate button of the dialog."""
        reason_box = self.dialog.get_by_role("textbox", name="Reason")
        reason_box.fill(reason)
        expect(reason_box).to_have_value(reason)
        self.dialog.get_by_role("button", name="Deactivate", exact=True).click()

    def assert_blocked_by_mappings(self, reason, mapped_count):
        """Deactivate is refused while mappings exist: verify the listed mappings, then Cancel."""
        self._enter_reason_and_confirm(reason)

        # Still open = nothing was deactivated
        expect(self.dialog).to_be_visible()
        expect(self.toast.filter(has_text=f"{self.code} deactivated.")).to_have_count(0)

        active_mappings = self.dialog.get_by_role("list", name="Active mappings")
        expect(active_mappings.get_by_role("listitem")).to_have_count(mapped_count)

        self.dialog.get_by_role("button", name="Cancel", exact=True).click()
        expect(self.dialog).not_to_be_visible()

    def deactivate(self, reason):
        """Give the reason, deactivate, and assert the "<code> deactivated." toast and the closed dialog."""
        self._enter_reason_and_confirm(reason)
        saved = self.toast.filter(has_text=f"{self.code} deactivated.")
        expect(saved).to_be_visible()
        saved.locator("xpath=..").get_by_role("button", name="Dismiss").click()
        expect(self.dialog).not_to_be_visible()