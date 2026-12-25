import calendar
from datetime import datetime

from playwright.sync_api import Page, expect


class Grades:

    def __init__(self, page: Page):
        self.page = page
        self.dialog = page.get_by_role("dialog").filter(
            has=page.get_by_role("heading", name="Add grade", exact=True)
        )

    def fill_grade(self, data):
        """Fill the grade using JSON data."""
        self.add_grade()

        grade_code = self.fill_basic_information(data["basic_information"])
        self.fill_band(data["band"])
        self.fill_level(data["level"])
        self.fill_description(data["description"])
        self.select_effective_date()
        self.select_effective_to()
        self.fill_display_order(data["display_order"])
        self.submit_grade()

        grade_name = data["basic_information"]["grade_name"]

        self.verify_form_visible(grade_code, grade_name, data)

        return grade_code, grade_name

    def add_grade(self):
        self.page.get_by_role("button", name="Add grade", exact=True).click()

    def fill_basic_information(self, data):
        # Enable manual code entry
        manual_switch = self.dialog.get_by_role("switch", name="Enter code manually")
        if not manual_switch.is_checked():
            manual_switch.locator("xpath=ancestor::label[1]").click()

        expect(manual_switch).to_be_checked()

        # Generate unique code from JSON prefix and timestamp
        code_box = self.dialog.get_by_role("textbox", name="Code", exact=True)
        grade_code = f"{data['grade_code']}{datetime.now():%y%m%d%H%M%S}"
        code_box.fill(grade_code)
        expect(code_box).to_have_value(grade_code)

        self.dialog.get_by_role("textbox", name="Name", exact=True).fill(data["grade_name"])

        return grade_code

    def fill_band(self, data):
        self.dialog.get_by_role("textbox", name="Band", exact=True).fill(str(data))

    def fill_level(self, data):
        self.dialog.get_by_role("spinbutton", name="Level / rank", exact=True).fill(str(data))

    def fill_description(self, data):
        self.dialog.get_by_role("textbox", name="Description", exact=True).fill(data)

    def select_effective_date(self):
        trigger = self.dialog.locator(".field").filter(
            has=self.page.locator("label", has_text="Effective from")
        ).locator("button.date-field__trigger")

        trigger.scroll_into_view_if_needed()
        trigger.click()

        self.page.get_by_role("dialog", name="Effective from calendar").get_by_role(
            "button", name="Today", exact=True
        ).click()

    def select_effective_to(self):
        # Effective to = last day of the current month, so it is never before Effective from
        today = datetime.now()
        last_day = calendar.monthrange(today.year, today.month)[1]

        trigger = self.dialog.locator(".field").filter(
            has=self.page.locator("label", has_text="Effective to")
        ).locator("button.date-field__trigger")

        trigger.scroll_into_view_if_needed()
        trigger.click()

        self.page.get_by_role("dialog", name="Effective to calendar").locator("button").filter(
            has_text=str(last_day)
        ).first.click()

    def fill_display_order(self, data):
        self.dialog.get_by_role("spinbutton", name="Display order").fill(str(data))

    def submit_grade(self):
        self.dialog.get_by_role("button", name="Create grade", exact=True).click()

    def verify_form_visible(self, grade_code, grade_name, data):
        # Verify creation form is closed
        expect(self.dialog).not_to_be_visible()

        # Search and verify the newly created record
        self.page.get_by_role("searchbox", name="Search").fill(grade_name)

        new_row = self.page.get_by_role("row").filter(
            has=self.page.get_by_role("button", name=grade_code, exact=True)
        )

        expect(new_row).to_be_visible()
        expect(new_row.get_by_role("cell", name=grade_name, exact=True)).to_be_visible()
        expect(new_row.locator('td[data-label="Band"]')).to_have_text(str(data["band"]))
        expect(new_row.locator('td[data-label="Level"]')).to_have_text(str(data["level"]))
