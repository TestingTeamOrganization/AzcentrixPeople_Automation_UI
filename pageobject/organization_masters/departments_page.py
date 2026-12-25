from datetime import datetime

from playwright.sync_api import Page, expect


class Departments:

    def __init__(self, page):
        self.page = page

    def fill_department(self, data):
        """Fill the department using JSON data."""

        self.add_department()

        department_code = self.fill_basic_information(
            data["basic_information"]
        )

        self.fill_description(data["description"])

        self.select_effective_date()

        self.fill_display_order(data["display_order"])

        self.submit_department()

        department_name = data["basic_information"]["department_name"]

        # Search the saved record by name and verify it is listed
        self.verify_form_visible(department_code, department_name)

        # Return the saved code and name so the test can assert them
        return department_code, department_name

    def add_department(self):

        self.page.get_by_role(
            "button", name="Add department", exact=True
        ).click()

    def fill_basic_information(self, data):

        # Enable manual code entry
        manual_switch = self.page.get_by_role(
            "switch", name="Enter code manually"
        )

        if not manual_switch.is_checked():
            self.page.locator("label.switch").filter(
                has=manual_switch
            ).click()

        expect(manual_switch).to_be_checked()

        # Department code - base value from JSON + timestamp
        code_box = self.page.get_by_role(
            "textbox", name="Code", exact=True
        )

        department_code = (
            f"{data['department_code']}{datetime.now():%y%m%d%H%M%S}"
        )

        code_box.fill(department_code)

        # Read back the entered code and verify
        entered_code = code_box.input_value()

        assert entered_code == department_code, (
            f"Department code mismatch: entered "
            f"'{department_code}', input holds '{entered_code}'"
        )

        # Department name
        self.page.get_by_role(
            "textbox", name="Name", exact=True
        ).fill(data["department_name"])

        # Short name
        self.page.get_by_role(
            "textbox", name="Short name", exact=True
        ).fill(data["short_name"])

        return department_code

    def fill_description(self, data):

        # Description
        self.page.get_by_role(
            "textbox", name="Description", exact=True
        ).fill(data)

    def select_effective_date(self):

        # Open Effective From calendar
        trigger = self.page.locator(".field").filter(
            has=self.page.locator(
                "label", has_text="Effective from"
            )
        ).locator("button.date-field__trigger")

        # Bring calendar trigger into view
        trigger.scroll_into_view_if_needed()

        trigger.click()

        # Select current date using Today button
        self.page.get_by_role(
            "dialog", name="Effective from calendar"
        ).get_by_role(
            "button", name="Today", exact=True
        ).click()

    def fill_display_order(self, data):

        # Display order
        self.page.get_by_role(
            "spinbutton", name="Display order"
        ).fill(str(data))

    def submit_department(self):

        # Create department
        self.page.get_by_role(
            "button", name="Create department", exact=True
        ).click()

    def verify_form_visible(self, department_code, department_name):

        # Verify creation form is closed
        expect(
            self.page.get_by_role(
                "dialog", name="Add department", exact=True
            )
        ).not_to_be_visible()

        # Search the department by name
        self.page.get_by_role(
            "searchbox", name="Search"
        ).fill(department_name)

        # Find the newly created department using its unique code
        new_row = self.page.get_by_role("row").filter(
            has=self.page.get_by_role(
                "button", name=department_code, exact=True
            )
        )

        # Verify the newly created department is listed
        expect(new_row).to_be_visible()

        # Verify department name
        expect(
            new_row.get_by_role(
                "cell", name=department_name, exact=True
            )
        ).to_be_visible()