
from datetime import datetime

from playwright.sync_api import Page, expect


class BusinessUnits:

    def __init__(self, page):
        self.page = page

    def fill_business_unit(self, data):
        """Fill the business unit using JSON data."""

        self.add_business_unit()

        business_unit_code = self.fill_basic_information(
            data["basic_information"]
        )

        self.select_legal_entity(data["legal_entity"])

        self.fill_description(data["description"])

        self.select_effective_date()

        self.fill_display_order(data["display_order"])

        self.submit_business_unit()

        # Search the saved record by its name (not its code) and verify it appears
        business_unit_name = data["basic_information"]["business_unit_name"]
        self.verify_form_visible(business_unit_code, business_unit_name)

        # Return the saved code and name so the test can assert them
        return business_unit_code, business_unit_name

    def add_business_unit(self):
        self.page.get_by_role("button", name="Add business unit", exact=True).click()

    def fill_basic_information(self, data):

        # Enable manual code entry.
        # The real checkbox (role=switch) is hidden behind its <label class="switch">,
        # so clicking the input is intercepted. Click the label instead, then confirm it is on.
        manual_switch = self.page.get_by_role("switch", name="Enter code manually")
        if not manual_switch.is_checked():
            self.page.locator("label.switch").filter(has=manual_switch).click()
        expect(manual_switch).to_be_checked()

        # Business unit code - base value from JSON + timestamp
        code_box = self.page.get_by_role("textbox", name="Code", exact=True)

        business_unit_code = (f"{data['business_unit_code']}{datetime.now():%y%m%d%H%M%S}")

        code_box.fill(business_unit_code)

        # Read back the entered code and verify
        entered_code = code_box.input_value()

        assert entered_code == business_unit_code, (f"Business unit code mismatch: entered "
            f"'{business_unit_code}', input holds '{entered_code}'")

        # Business unit name
        self.page.get_by_role("textbox", name="Name", exact=True).fill(data["business_unit_name"])

        # Short name
        self.page.get_by_role("textbox", name="Short name", exact=True).fill(data["short_name"])

        return business_unit_code

    def select_legal_entity(self, data):

        # Select legal entity
        self.page.get_by_role("combobox", name="Legal entity").select_option(label=data)

    def fill_description(self, data):

        # Description
        self.page.get_by_role("textbox", name="Description").fill(data)

    def select_effective_date(self):

        # Open Effective From calendar
        trigger = self.page.locator(".field").filter(has=self.page.locator(
                "label", has_text="Effective from")).locator("button.date-field__trigger")

        # Bring calendar trigger into view
        trigger.scroll_into_view_if_needed()

        trigger.click()

        # Select current date using Today button
        self.page.get_by_role("dialog", name="Effective from calendar"
        ).get_by_role("button", name="Today", exact=True).click()

    def fill_display_order(self, data):

        # Display order
        self.page.get_by_role("spinbutton", name="Display order").fill(str(data))

    def submit_business_unit(self):

        # Create business unit
        self.page.get_by_role("button", name="Create business unit").click()

    def verify_form_visible(self, business_unit_code, business_unit_name):

        # Verify creation form is closed
        expect(self.page.get_by_role("dialog", name="Add business unit")).not_to_be_visible()

        # Put the business unit name in the search bar
        self.page.get_by_role("searchbox", name="Search").fill(business_unit_name)

        # Find the row for this run's code. The code is a button in the Code column,
        # and the same name can exist from earlier runs, so the code identifies the row.
        new_row = self.page.get_by_role("row").filter(
            has=self.page.get_by_role("button", name=business_unit_code, exact=True))

        # Verify the newly created business unit is listed with the expected name
        expect(new_row).to_be_visible()
        expect(new_row.get_by_role("cell", name=business_unit_name, exact=True)).to_be_visible()
