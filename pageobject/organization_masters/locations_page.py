from datetime import datetime

from playwright.sync_api import Page, expect


class Locations:

    def __init__(self, page: Page):
        self.page = page

    def fill_location(self, data):
        """Fill the location using JSON data."""

        self.add_location()

        location_code = self.fill_basic_information(data["basic_information"])

        # Legal entity first: the Location type list depends on it
        self.select_legal_entity(data["legal_entity"])

        self.select_location_type(data["location_type"])

        # Required address fields (country, state, city)
        self.fill_address(data)

        # Optional address fields (address lines, postal code, district, landmark)
        self.fill_address_details(data["address"])

        # Geo-location and geo-fence values
        self.fill_geo_details(data["geo"])

        self.select_timezone(data["timezone"])

        self.set_attendance_allowed(data["attendance_allowed"])

        self.fill_description(data["description"])

        self.select_effective_date()

        self.fill_display_order(data["display_order"])

        self.submit_location()

        location_name = data["basic_information"]["location_name"]

        # Search the saved location by name in the search bar and verify it is listed
        self.verify_form_visible(location_code, location_name)

        # Return the saved code and name so the test can assert them
        return location_code, location_name

    def add_location(self):
        self.page.get_by_role("button", name="Add location", exact=True).click()

    def fill_basic_information(self, data):

        # Enable manual code entry
        manual_switch = self.page.get_by_role("switch", name="Enter code manually")

        if not manual_switch.is_checked():
            self.page.locator("label.switch").filter(has=manual_switch).click()

        expect(manual_switch).to_be_checked()

        # Location code
        code_box = self.page.get_by_role("textbox", name="Code", exact=True)

        location_code = (f"{data['location_code']}{datetime.now():%y%m%d%H%M%S}")

        code_box.fill(location_code)

        # Verify entered location code
        entered_code = code_box.input_value()

        assert entered_code == location_code, (f"Location code mismatch: entered " 
                                               f"'{location_code}', input holds '{entered_code}'")

        # Location name
        self.page.get_by_role("textbox", name="Name", exact=True).fill(data["location_name"])

        # Short name
        self.page.get_by_role("textbox", name="Short name", exact=True).fill(data["short_name"])

        return location_code

    def select_legal_entity(self, data):

        self.page.get_by_role("combobox", name="Legal entity").select_option(label=data)

    def select_location_type(self, data):

        # Location type (required)
        self.page.get_by_role("combobox", name="Location type").select_option(label=data)

    def fill_address(self, data):

        # Country (required)
        self.page.get_by_role("combobox", name="Country").select_option(label=data["country"])

        # State / Province (required)
        self.page.get_by_role("textbox", name="State / Province", exact=True).fill(data["state"])

        # City (required)
        self.page.get_by_role("textbox", name="City", exact=True).fill(data["city"])

    def fill_address_details(self, data):

        # Address line 1
        self.page.get_by_role("textbox", name="Address line 1", exact=True).fill(data["address_line1"])

        # Address line 2
        self.page.get_by_role("textbox", name="Address line 2", exact=True).fill(data["address_line2"])

        # Postal / ZIP code
        self.page.get_by_role("textbox", name="Postal / ZIP code", exact=True).fill(data["postal_code"])

        # District
        self.page.get_by_role("textbox", name="District", exact=True).fill(data["district"])

        # Landmark
        self.page.get_by_role("textbox", name="Landmark", exact=True).fill(data["landmark"])

    def fill_geo_details(self, data):

        # Latitude
        self.page.get_by_role("spinbutton", name="Latitude", exact=True).fill(str(data["latitude"]))

        # Longitude
        self.page.get_by_role("spinbutton", name="Longitude", exact=True).fill(str(data["longitude"]))

        # Geo-fence radius in metres
        self.page.get_by_role("spinbutton", name="Geo-fence radius (m)", exact=True
        ).fill(str(data["geo_fence_radius"]))

    def set_attendance_allowed(self, value):

        # The switch is labelled with its current value ("No" / "Yes").
        # Its input is hidden behind the <label class="switch">, so click the label.
        attendance = self.page.get_by_role("switch", name="No", exact=True)

        if attendance.is_checked() != value:
            self.page.locator("label.switch").filter(has=attendance).click()

        expect(
            self.page.get_by_role("switch", name="Yes" if value else "No", exact=True)
        ).to_be_checked(checked=value)

    def select_timezone(self, data):

        # Timezone (required)
        self.page.get_by_role("combobox", name="Timezone").select_option(label=data)

    def fill_description(self, data):

        self.page.get_by_role("textbox", name="Description").fill(data)

    def select_effective_date(self):

        trigger = (self.page.locator(".field").filter(has=self.page.locator(
            "label", has_text="Effective from"))
                   .locator("button.date-field__trigger"))

        trigger.scroll_into_view_if_needed()

        trigger.click()

        self.page.get_by_role("dialog", name="Effective from calendar").get_by_role(
            "button", name="Today", exact=True).click()

    def fill_display_order(self, data):

        self.page.get_by_role("spinbutton", name="Display order").fill(str(data))

    def submit_location(self):

        self.page.get_by_role("button", name="Create location").click()

    def verify_form_visible(self, location_code, location_name):

        # Verify creation form is closed
        expect(self.page.get_by_role("dialog", name="Add location")).not_to_be_visible()

        search_box = self.page.get_by_role("searchbox", name="Search")

        # Search by location name and verify the record is listed
        search_box.fill(location_name)
        self.verify_row_listed(location_code, location_name)

        # Search by location code and verify the same record is listed
        search_box.fill(location_code)
        self.verify_row_listed(location_code, location_name)

    def verify_row_listed(self, location_code, location_name):

        # The code is a button in the results table. Earlier runs can leave rows
        # with the same name, so the code identifies this run's row.
        new_row = self.page.get_by_role("row").filter(
            has=self.page.get_by_role(
                "button", name=location_code, exact=True
            )
        )

        expect(new_row).to_be_visible()

        # Check the Name cell in that row
        expect(
            new_row.get_by_role(
                "cell", name=location_name, exact=True
            )
        ).to_be_visible()