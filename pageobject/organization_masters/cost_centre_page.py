import calendar
from datetime import datetime

from playwright.sync_api import Page, expect


class CostCenters:

    def __init__(self, page: Page):
        self.page = page
        self.dialog = page.get_by_role("dialog").filter(
            has=page.get_by_role("heading", name="Add cost center", exact=True)
        )

    def fill_cost_center(self, data):
        """Fill the cost center using JSON data."""
        self.add_cost_center()

        cost_center_code = self.fill_basic_information(data["basic_information"])
        self.fill_legal_entity(data["legal_entity"])
        self.fill_external_reference(data["external_reference"])
        self.fill_description(data["description"])
        self.select_effective_date()
        self.select_effective_to()
        self.fill_display_order(data["display_order"])
        self.submit_cost_center()

        cost_center_name = data["basic_information"]["cost_center_name"]

        self.verify_form_visible(cost_center_code, cost_center_name, data)

        return cost_center_code, cost_center_name

    def add_cost_center(self):
        self.page.get_by_role("button", name="Add cost center", exact=True).click()

    def fill_basic_information(self, data):
        # Enable manual code entry
        manual_switch = self.dialog.get_by_role("switch", name="Enter code manually")
        if not manual_switch.is_checked():
            manual_switch.locator("xpath=ancestor::label[1]").click()

        expect(manual_switch).to_be_checked()

        # Generate unique code from JSON prefix and timestamp
        code_box = self.dialog.get_by_role("textbox", name="Code", exact=True)
        cost_center_code = f"{data['cost_center_code']}{datetime.now():%y%m%d%H%M%S}"
        code_box.fill(cost_center_code)
        expect(code_box).to_have_value(cost_center_code)

        self.dialog.get_by_role("textbox", name="Name", exact=True).fill(data["cost_center_name"])
        self.dialog.get_by_role("textbox", name="Short name", exact=True).fill(data["short_name"])

        return cost_center_code

    def fill_legal_entity(self, data):
        self.dialog.get_by_role("combobox", name="Legal entity", exact=True).select_option(label=data)

    def fill_external_reference(self, data):
        self.dialog.get_by_role("textbox", name="External / ERP reference", exact=True).fill(str(data))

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

    def submit_cost_center(self):
        self.dialog.get_by_role("button", name="Create cost center", exact=True).click()

    def verify_form_visible(self, cost_center_code, cost_center_name, data):
        # Verify creation form is closed
        expect(self.dialog).not_to_be_visible()

        # Search and verify the newly created record
        self.page.get_by_role("searchbox", name="Search").fill(cost_center_name)

        new_row = self.page.get_by_role("row").filter(
            has=self.page.get_by_role("button", name=cost_center_code, exact=True)
        )

        expect(new_row).to_be_visible()
        expect(new_row.get_by_role("cell", name=cost_center_name, exact=True)).to_be_visible()
        expect(new_row.locator('td[data-label="Legal entity"]')).to_have_text(data["legal_entity"].split(" - ", 1)[0])
        expect(new_row.locator('td[data-label="External reference"]')).to_have_text(str(data["external_reference"]))
