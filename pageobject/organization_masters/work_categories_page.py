import calendar
from datetime import datetime

from playwright.sync_api import Page, expect


class WorkerCategories:

    def __init__(self, page: Page):
        self.page = page
        self.dialog = page.get_by_role("dialog").filter(
            has=page.get_by_role("heading", name="Add worker category", exact=True)
        )

    def fill_worker_category(self, data):
        """Fill the worker category using JSON data."""
        self.add_worker_category()

        worker_category_code = self.fill_basic_information(data["basic_information"])
        self.fill_description(data["description"])
        self.select_effective_date()
        self.select_effective_to()
        self.fill_display_order(data["display_order"])
        self.submit_worker_category()

        worker_category_name = data["basic_information"]["worker_category_name"]

        self.verify_form_visible(worker_category_code, worker_category_name, data)

        return worker_category_code, worker_category_name

    def add_worker_category(self):
        self.page.get_by_role("button", name="Add worker category", exact=True).click()

    def fill_basic_information(self, data):
        # Enable manual code entry
        manual_switch = self.dialog.get_by_role("switch", name="Enter code manually")
        if not manual_switch.is_checked():
            manual_switch.locator("xpath=ancestor::label[1]").click()

        expect(manual_switch).to_be_checked()

        # Generate unique code from JSON prefix and timestamp
        code_box = self.dialog.get_by_role("textbox", name="Code", exact=True)
        worker_category_code = f"{data['worker_category_code']}{datetime.now():%y%m%d%H%M%S}"
        code_box.fill(worker_category_code)
        expect(code_box).to_have_value(worker_category_code)

        self.dialog.get_by_role("textbox", name="Name", exact=True).fill(data["worker_category_name"])
        self.dialog.get_by_role("textbox", name="Short name", exact=True).fill(data["short_name"])

        return worker_category_code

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

    def submit_worker_category(self):
        self.dialog.get_by_role("button", name="Create worker category", exact=True).click()

    def verify_form_visible(self, worker_category_code, worker_category_name, data):
        # Verify creation form is closed
        expect(self.dialog).not_to_be_visible()

        # Search and verify the newly created record
        self.page.get_by_role("searchbox", name="Search").fill(worker_category_name)

        new_row = self.page.get_by_role("row").filter(
            has=self.page.get_by_role("button", name=worker_category_code, exact=True)
        )

        expect(new_row).to_be_visible()
        expect(new_row.get_by_role("cell", name=worker_category_name, exact=True)).to_be_visible()
        expect(new_row.locator('td[data-label="Short name"]')).to_have_text(data["basic_information"]["short_name"])
