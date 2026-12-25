
from datetime import datetime

from playwright.sync_api import expect


class Designations:

    def __init__(self, page):
        self.page = page

    def fill_designation(self, data):
        """Fill the designation using JSON data."""

        self.add_designation()

        designation_code = self.fill_basic_information(
            data["basic_information"]
        )

        self.fill_description(data["description"])
        self.select_effective_date()
        self.fill_display_order(data["display_order"])

        self.submit_designation()

        designation_name = data["basic_information"]["designation_name"]

        # Search the saved record and verify it is listed
        self.verify_form_visible(
            designation_code,
            designation_name
        )

        # Return saved code and name
        return designation_code, designation_name

    def add_designation(self):

        self.page.get_by_role(
            "button",
            name="Add designation",
            exact=True
        ).click()

    def fill_basic_information(self, data):

        # Enable manual code entry
        manual_switch = self.page.get_by_role(
            "switch",
            name="Enter code manually"
        )

        if data.get("manual_code", True):

            if not manual_switch.is_checked():
                self.page.locator("label.switch").filter(
                    has=manual_switch
                ).click()

            expect(manual_switch).to_be_checked()

            # Designation code - JSON base value + timestamp
            code_box = self.page.get_by_role(
                "textbox",
                name="Code",
                exact=True
            )

            designation_code = (
                f"{data['designation_code']}"
                f"{datetime.now():%y%m%d%H%M%S}"
            )

            code_box.fill(designation_code)

            # Verify entered code
            entered_code = code_box.input_value()

            assert entered_code == designation_code, (
                f"Designation code mismatch: "
                f"expected '{designation_code}', "
                f"actual '{entered_code}'"
            )

        else:
            # Code will be generated automatically on save
            designation_code = None

        # Designation name
        self.page.get_by_role(
            "textbox",
            name="Name",
            exact=True
        ).fill(data["designation_name"])

        # Short name
        self.page.get_by_role(
            "textbox",
            name="Short name",
            exact=True
        ).fill(data.get("short_name", ""))

        return designation_code

    def fill_description(self, data):

        self.page.get_by_role(
            "textbox",
            name="Description",
            exact=True
        ).fill(data)

    def select_effective_date(self):

        # Open Effective From calendar
        trigger = self.page.locator(
            ".field"
        ).filter(
            has=self.page.locator(
                "label",
                has_text="Effective from"
            )
        ).locator(
            "button.date-field__trigger"
        )

        trigger.scroll_into_view_if_needed()
        trigger.click()

        # Select current date
        self.page.get_by_role(
            "dialog"
        ).get_by_role(
            "button",
            name="Today",
            exact=True
        ).click()

    def fill_display_order(self, data):

        self.page.get_by_role(
            "spinbutton",
            name="Display order"
        ).fill(str(data))

    def submit_designation(self):

        self.page.get_by_role(
            "button",
            name="Create designation",
            exact=True
        ).click()

    def verify_form_visible(
        self,
        designation_code,
        designation_name
    ):

        # Verify creation form is closed
        expect(
            self.page.get_by_role(
                "dialog",
                name="Add designation",
                exact=True
            )
        ).not_to_be_visible()

        # Search saved designation
        search_box = self.page.get_by_role(
            "searchbox",
            name="Search"
        )

        search_box.fill(designation_name)

        # Find the newly created record
        if designation_code:

            new_row = self.page.get_by_role(
                "row"
            ).filter(
                has=self.page.get_by_role(
                    "button",
                    name=designation_code,
                    exact=True
                )
            )

        else:
            new_row = self.page.get_by_role(
                "row"
            ).filter(
                has=self.page.get_by_role(
                    "cell",
                    name=designation_name,
                    exact=True
                )
            )

        # Verify designation is listed
        expect(new_row).to_be_visible()

        # Verify designation name
        expect(
            new_row.get_by_role(
                "cell",
                name=designation_name,
                exact=True
            )
        ).to_be_visible()
