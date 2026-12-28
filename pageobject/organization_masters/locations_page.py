import re

from playwright.sync_api import expect

from pageobject.organization_masters.base_master_page import BaseMasterPage


class Locations(BaseMasterPage):
    """Locations screen: the long form. Common steps come from BaseMasterPage."""

    LABEL = "location"
    REQUIRED_FIELDS = (
        ("textbox", "Name"),
        ("combobox", "Legal entity"),
        ("combobox", "Location type"),
        ("combobox", "Country"),
        ("textbox", "State / Province"),
        ("textbox", "City"),
        ("combobox", "Timezone"),
    )

    def fill_location(self, data):
        """Same method name the tests already call. Returns (code, name)."""
        return self.create(data)

    def fill_extra_fields(self, data):
        # Legal entity first: the Location type list depends on it
        self._select_label(
            self.dialog.get_by_role("combobox", name="Legal entity", exact=True), data["legal_entity"])
        self._select_label(
            self.dialog.get_by_role("combobox", name="Location type", exact=True), data["location_type"])

        self.fill_address(data)
        self.fill_address_details(data["address"])
        self.fill_geo_details(data["geo"])
        self._select_label(self.dialog.get_by_role("combobox", name="Timezone", exact=True), data["timezone"])
        self.set_attendance_allowed(data["attendance_allowed"])

    def fill_address(self, data):
        # Required: country, state, city. "City" must be exact, or it also matches "Vatican City" in Country
        self._select_label(self.dialog.get_by_role("combobox", name="Country", exact=True), data["country"])
        self._fill(self.dialog.get_by_role("textbox", name="State / Province", exact=True), data["state"])
        self._fill(self.dialog.get_by_role("textbox", name="City", exact=True), data["city"])

    def fill_address_details(self, data):
        # Optional: address lines, postal code, district, landmark
        self._fill(self.dialog.get_by_role("textbox", name="Address line 1", exact=True), data["address_line1"])
        self._fill(self.dialog.get_by_role("textbox", name="Address line 2", exact=True), data["address_line2"])
        self._fill(self.dialog.get_by_role("textbox", name="Postal / ZIP code", exact=True), data["postal_code"])
        self._fill(self.dialog.get_by_role("textbox", name="District", exact=True), data["district"])
        self._fill(self.dialog.get_by_role("textbox", name="Landmark", exact=True), data["landmark"])

    def fill_geo_details(self, data):
        # Geo-location and geo-fence (radius in metres)
        self._fill(self.dialog.get_by_role("spinbutton", name="Latitude", exact=True), data["latitude"])
        self._fill(self.dialog.get_by_role("spinbutton", name="Longitude", exact=True), data["longitude"])
        self._fill(self.dialog.get_by_role("spinbutton", name="Geo-fence radius (m)", exact=True),
                   data["geo_fence_radius"])

    def set_attendance_allowed(self, value):
        # The switch is named after its current value ("Yes" / "No"), so match either,
        # never a fixed one. Its input is hidden behind the <label>, so click the label.
        attendance = self.dialog.get_by_role("switch", name=re.compile(r"^(Yes|No)$"))
        if attendance.is_checked() != value:
            attendance.locator("xpath=ancestor::label[1]").click()
        expect(attendance).to_be_checked(checked=value)