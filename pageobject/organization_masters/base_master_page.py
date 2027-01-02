import re
from datetime import datetime

from playwright.sync_api import Locator, Page, expect
from pageobject.list_search import ListSearch
from pageobject.date_picker import DatePicker


class BaseMasterPage:
    """Create-form flow shared by every Organization Master screen.

    A master sets LABEL (and the two flags below) and overrides the two hooks when its
    form has extra fields:
        fill_extra_fields(data)         - extra inputs, filled before the description
        verify_extra_columns(row, data) - extra columns checked in the saved list row
    """

    LABEL = ""                   # e.g. "employment type" -> "Add employment type" button and dialog heading
    HAS_EFFECTIVE_TO = False     # True when the form also has an "Effective to" date
    SHORT_NAME_COLUMN = False    # True when the list shows a "Short name" column to verify
    REQUIRED_FIELDS = (("textbox", "Name"),)

    def __init__(self, page: Page):
        self.page = page
        self.date_picker = DatePicker(page)
        # JSON keys follow the label: "employment type" -> employment_type_code / employment_type_name
        self._key = self.LABEL.replace(" ", "_")
        # Every form locator is scoped to this dialog, so nothing on the list page behind it can match
        self.dialog = page.get_by_role("dialog", name=f"Add {self.LABEL}", exact=True).last
        self.toast = page.locator(".toaster .toast__text")
        # Shared list search (works for both search designs)
        self.list_search = ListSearch(page)
        self.created_code = None

    # ------------------------------------------------------------------
    # The one entry point: open, fill, save, verify
    # ------------------------------------------------------------------

    def create(self, data):
        """Create the record from JSON data and verify it. Returns (code, name)."""
        basic = data["basic_information"]

        self.page.get_by_role("button", name=f"Add {self.LABEL}", exact=True).click()
        # Fails here, with a clear message, if the form did not open
        expect(self.dialog).to_be_visible()

        code = self.fill_basic_information(basic)
        self.fill_extra_fields(data)
        self.fill_description(data["description"])
        effective_dates = data.get("effective_dates", {})
        use_date_picker = effective_dates.get("use_date_picker", True)
        self.select_effective_from(
            effective_dates.get("effective_from"), use_date_picker=use_date_picker)
        if self.HAS_EFFECTIVE_TO:
            self.select_effective_to(
                effective_dates.get("effective_to"), use_date_picker=use_date_picker)
        self.fill_display_order(data["display_order"])
        self.submit()

        name = basic[f"{self._key}_name"]
        self.verify_created(code, name, data)
        # verify_created() knows the real code even when the application generated it
        return self.created_code, name

    def verify_empty_form_validation(self):
        """Submit a blank form and verify the shared message and configured required fields."""
        self.page.get_by_role("button", name=f"Add {self.LABEL}", exact=True).click()
        expect(self.dialog).to_be_visible()
        self.submit()

        expect(self.page.get_by_text("Please correct the highlighted fields.", exact=True)).to_be_visible()
        for role, label in self.REQUIRED_FIELDS:
            field = self.dialog.get_by_role(role, name=label).first
            expect(field).to_have_attribute("aria-invalid", "true")

        self.dialog.get_by_role("button", name="Cancel", exact=True).first.click()
        expect(self.dialog).not_to_be_visible()

    # ------------------------------------------------------------------
    # Hooks for masters with extra fields
    # ------------------------------------------------------------------

    def fill_extra_fields(self, data):
        """Override for fields between the basic information and the description."""

    def verify_extra_columns(self, row: Locator, data):
        """Override to check extra columns of the saved row."""

    # ------------------------------------------------------------------
    # Helpers: every value typed or selected is read back
    # ------------------------------------------------------------------

    def _fill(self, locator: Locator, value):
        locator.fill(str(value))
        expect(locator).to_have_value(str(value))

    def _select_label(self, locator: Locator, label):
        locator.select_option(label=label)
        expect(locator.locator("option:checked")).to_have_text(label)

    # ------------------------------------------------------------------
    # Form steps
    # ------------------------------------------------------------------

    def fill_basic_information(self, data):
        """Code (manual: JSON prefix + timestamp, or auto-generated), name and, when present, short name.

        "manual_code": false in the JSON leaves the code to the application; the code is then
        read from the save toast in verify_created() and None is returned here.
        """
        code = None
        if data.get("manual_code", True):
            manual_switch = self.dialog.get_by_role("switch", name="Enter code manually")
            if not manual_switch.is_checked():
                # The real checkbox sits behind its <label>, so click the label
                manual_switch.locator("xpath=ancestor::label[1]").click()
            expect(manual_switch).to_be_checked()

            # Unique code = prefix from JSON + timestamp, so every run creates a new record
            code = f"{data[f'{self._key}_code']}{datetime.now():%y%m%d%H%M%S}"
            self._fill(self.dialog.get_by_role("textbox", name="Code", exact=True), code)

        self._fill(self.dialog.get_by_role("textbox", name="Name", exact=True), data[f"{self._key}_name"])
        # Some masters (grade, work location type) have no short name
        if "short_name" in data:
            self._fill(self.dialog.get_by_role("textbox", name="Short name", exact=True), data["short_name"])
        return code

    def fill_description(self, value):
        self._fill(self.dialog.get_by_role("textbox", name="Description", exact=True), value)

    def fill_display_order(self, value):
        self._fill(self.dialog.get_by_role("spinbutton", name="Display order"), value)

    def select_effective_from(self, json_value=None, use_date_picker=True):
        self.date_picker.select_date(
            "Effective from", "today", use_date_picker=use_date_picker,
            json_value=json_value, scope=self.dialog)

    def select_effective_to(self, json_value=None, use_date_picker=True):
        self.date_picker.select_date(
            "Effective to", "month_end", use_date_picker=use_date_picker,
            json_value=json_value, scope=self.dialog)

    def submit(self):
        self.dialog.get_by_role("button", name=f"Create {self.LABEL}", exact=True).click()

    # ------------------------------------------------------------------
    # Assertions after saving
    # ------------------------------------------------------------------

    def verify_created(self, code, name, data):
        """Toast, closed form, and the new row in the list (found by its unique code)."""
        if code is None:
            # Auto-generated code: the toast is "<CODE> saved." - take the code from it
            saved = self.toast.filter(has_text=re.compile(r"^\S+ saved\.$")).first
            expect(saved).to_be_visible()
            code = saved.inner_text().split(" saved.")[0]
            saved.locator("xpath=..").get_by_role("button", name="Dismiss").click()
        else:
            # Several toasts can be on screen, so pick the one for this record
            saved = self.toast.filter(has_text=f"{code} saved.")
            expect(saved).to_be_visible()
            saved.locator("xpath=..").get_by_role("button", name="Dismiss").click()
        expect(self.dialog).not_to_be_visible()

        # Search by name, then find this run's row by its unique code (older runs share the name)
        self.list_search.search(name)
        row = self.page.get_by_role("row").filter(
            has_text=code)
        expect(row).to_be_visible()
        expect(row).to_contain_text(name)

        if self.SHORT_NAME_COLUMN:
            expect(row.locator('td[data-label="Short name"]')).to_have_text(
                data["basic_information"]["short_name"])
        self.verify_extra_columns(row, data)
        self.created_code = code