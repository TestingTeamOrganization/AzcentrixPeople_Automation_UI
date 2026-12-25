from datetime import datetime

from playwright.sync_api import Page, expect


class SubDepartments:

    def __init__(self, page):
        self.page = page

    def fill_sub_department(self, data):
        """Fill the sub department using JSON data."""

        self.add_sub_department()

        sub_department_code = self.fill_basic_information(data["basic_information"])

        self.select_department(data["department"])

        self.fill_description(data["description"])

        self.select_effective_date()

        self.fill_display_order(data["display_order"])

        self.submit_sub_department()

        sub_department_name = data["basic_information"]["sub_department_name"]

        # Search the saved record by name and verify it is listed with its parent department
        self.verify_form_visible(sub_department_code, sub_department_name, data["department"])

        # Return the saved code and name so the test can assert them
        return sub_department_code, sub_department_name

    def add_sub_department(self):

        self.page.get_by_role("button", name="Add sub department", exact=True).click()

    def fill_basic_information(self, data):

        # Enable manual code entry
        manual_switch = self.page.get_by_role("switch", name="Enter code manually")

        if not manual_switch.is_checked():
            self.page.locator("label.switch").filter(has=manual_switch).click()

        expect(manual_switch).to_be_checked()

        # Sub department code - base value from JSON + timestamp
        code_box = self.page.get_by_role("textbox", name="Code", exact=True)

        sub_department_code = (f"{data['sub_department_code']}{datetime.now():%y%m%d%H%M%S}")

        code_box.fill(sub_department_code)

        # Read back the entered code and verify
        entered_code = code_box.input_value()

        assert entered_code == sub_department_code, (f"Sub department code mismatch: entered "
            f"'{sub_department_code}', input holds '{entered_code}'")

        # Sub department name
        self.page.get_by_role("textbox", name="Name", exact=True).fill(data["sub_department_name"])

        # Short name
        self.page.get_by_role("textbox", name="Short name", exact=True).fill(data["short_name"])

        return sub_department_code

    def select_department(self, data):

        # Select parent department
        self.page.get_by_role("combobox", name="Department", exact=True).select_option(label=data)

    def fill_description(self, data):

        # Description
        self.page.get_by_role("textbox", name="Description", exact=True).fill(data)

    def select_effective_date(self):

        # Open Effective From calendar
        trigger = self.page.locator(".field").filter(has=self.page.locator(
                "label", has_text="Effective from")).locator("button.date-field__trigger")

        # Bring calendar trigger into view
        trigger.scroll_into_view_if_needed()

        trigger.click()

        # Select current date using Today button
        self.page.get_by_role("dialog", name="Effective from calendar").get_by_role(
            "button", name="Today", exact=True).click()

    def fill_display_order(self, data):

        # Display order
        self.page.get_by_role("spinbutton", name="Display order").fill(str(data))

    def submit_sub_department(self):

        # Create sub department
        self.page.get_by_role("button", name="Create sub department", exact=True).click()

    def verify_form_visible(
        self,
        sub_department_code,
        sub_department_name,
        department
    ):

        # Verify creation form is closed
        expect(
            self.page.get_by_role(
                "dialog", name="Add sub department", exact=True)).not_to_be_visible()

        # Search the saved record by sub department name
        self.page.get_by_role("searchbox", name="Search"
        ).fill(sub_department_name)

        # Find the newly created record using its unique code
        new_row = self.page.get_by_role("row").filter(
            has=self.page.get_by_role(
                "button", name=sub_department_code, exact=True))

        # Verify newly created sub department
        expect(new_row).to_be_visible()

        # Verify sub department name
        expect(new_row.get_by_role("cell", name=sub_department_name, exact=True
            )
        ).to_be_visible()

        # Extract department name from dropdown label
        department_name = department.split(" - ", 1)[1]

        # Verify mapped parent department
        expect(
            new_row.get_by_role(
                "cell", name=department_name, exact=True
            )
        ).to_be_visible()