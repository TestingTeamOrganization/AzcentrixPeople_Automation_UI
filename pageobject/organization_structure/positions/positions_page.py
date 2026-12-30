from datetime import datetime
import re

from playwright.sync_api import Page, expect

from pageobject.date_picker import DatePicker
from pageobject.navigation.navigation_page import NavigationPage


class Positions:
    """Page object for the Positions screen: create, edit, search and verify."""

    FIELDS = {"position_code": "Position code", "position_name": "Position name"}

    def __init__(self, page: Page):
        """Set up the page, the Add position dialog and the date picker."""
        self.page = page
        self.dialog = page.get_by_role("dialog").filter(
            has=page.get_by_role("heading", name="Add position", exact=True)
        )
        self.date_picker = DatePicker(page)

    def fill_position(self, data):
        """Run the legacy data-driven code/name required-field validation scenario."""
        self.add_position()
        for key, label in self.FIELDS.items():
            item = data[key]
            if type(item["check_alert"]) is not bool:
                raise ValueError(f"{key}.check_alert must be true or false")
            value = item["value"]
            if not value.strip() or not item["message"].strip():
                raise ValueError(f"{key} needs a value and an alert message")
            field = self._textbox(label)
            field.fill("" if item["check_alert"] else value)

        self.submit_position()
        self.verify_required_fields(data)
        self.cancel_position()
        return data["position_code"]["value"]

    def verify_required_fields(self, data):
        """Assert configured Position code/name errors, then fill expected values."""
        expect(self.dialog).to_be_visible()
        pending = [key for key in self.FIELDS if data[key]["check_alert"]]
        alerts = {
            key: self.dialog.get_by_text(data[key]["message"], exact=True)
            for key in self.FIELDS
        }
        for key, alert in alerts.items():
            if key in pending:
                expect(alert).to_be_visible()
            else:
                expect(alert).to_be_hidden()

        for index, key in enumerate(pending):
            field = self._textbox(self.FIELDS[key])
            field.fill(data[key]["value"])
            expect(field).to_have_value(data[key]["value"])
            for other in pending[index + 1:]:
                expect(alerts[other]).to_be_visible()

        for key, label in self.FIELDS.items():
            expect(self._textbox(label)).to_have_value(data[key]["value"])

    def _textbox(self, label):
        """Find a textbox by label, with or without the required * mark."""
        return self.dialog.get_by_role(
            "textbox",
            name=re.compile(r"^" + re.escape(label) + r"\s*\*?$", re.I),
        )

    def position_creation_validation(self, data):
        """Validate an empty Add form, check assignment errors, create, then Edit optional fields."""
        validation = data["validation"]
        mandatory = data["mandatory_fields"]
        optional = data.get("optional_fields", {})

        expect(self.page.get_by_role("row").nth(1)).to_be_visible()
        rows_before = self.page.get_by_role("row").count()
        url_before = self.page.url
        self.add_position()
        expect(self.dialog).to_be_visible()
        self.submit_position()

        expect(self.dialog).to_be_visible()
        expect(self.page).to_have_url(url_before)
        expect(self.page.get_by_role("row")).to_have_count(rows_before)

        for field_name, rule in validation.items():
            message = self.dialog.get_by_text(rule["message"], exact=True).first
            if rule["expected"]:
                expect(message).to_be_visible()
            else:
                expect(message).to_be_hidden()

        # Fill code, name and headcount with the existing method
        code = self.fill_basic_information(mandatory)
        name = mandatory["position_name"]

        # Legal entity: check the unmapped one first, then select the mapped one
        self.validate_dependency_errors(
            data.get("dependency_validation", {}),
            mandatory["legal_entity"],
        )

        self.select_organization_assignment({
            "department": mandatory["department"],
            "designation": mandatory["designation"],
        })
        self.select_reporting(optional)
        if mandatory.get("effective_from"):
            self.select_effective_from(mandatory["effective_from"])

        self.submit_position()
        expect(self.dialog).to_be_hidden()
        expect(self.page.get_by_role("heading", name=name, exact=True)).to_be_visible()
        expect(self.page.get_by_text(code, exact=True).last).to_be_visible()

        success = data["success"]
        if success["expected"]:
            assert success["verification"] == "position_created"

        if optional:
            self.edit_optional_fields(optional, mandatory)
        return code, name

    def select_effective_from(self, value):
        """Pick the Effective from date using the date picker."""
        self.date_picker.select_date("Effective from", value)

    def select_effective_to(self, value):
        """Pick the Effective to date using the date picker."""
        self.date_picker.select_date("Effective to", value)

    def edit_optional_fields(self, data, assignment):
        """Open Edit, fill the optional fields in dependency order, and save."""
        self.click_edit_button()
        expect(self.page.get_by_role("button", name="Save changes")).to_be_visible()

        if data.get("position_type"):
            self._select_on_page("Position type", data["position_type"])
        for key, label in (("description", "Description"),
                           ("responsibilities", "Responsibilities")):
            if data.get(key):
                self.page.get_by_label(label).fill(data[key])

        values = {**assignment, **data}
        # Parents first: changing Business unit or Location clears
        # Department and Designation, so those are selected again after.
        for key, label in (
            ("business_unit", "Business unit"),
            ("location", "Location"),
            ("department", "Department"),
            ("sub_department", "Sub department"),
            ("designation", "Designation"),
            ("grade", "Grade / band"),
            ("cost_center", "Cost center"),
            ("employment_type", "Employment type"),
        ):
            if values.get(key):
                self._select_on_page(label, values[key])

        if data.get("effective_to"):
            self.select_effective_to(data["effective_to"])
        self.page.get_by_role("button", name="Save changes", exact=True).click()
        expect(self.page.get_by_role("heading", name="Overview", exact=True)).to_be_visible()

    def add_position(self):
        """Open the Add position form."""
        self.page.get_by_role(
            "button", name="Add position", exact=True
        ).click()

    def fill_basic_information(self, data):
        """Fill code, name and other basic fields; return the unique code."""
        position_code = (
            f"{data['position_code']}"
            f"{datetime.now():%y%m%d%H%M%S}"
        )

        code_box = self.dialog.get_by_label("Position code", exact=False)
        code_box.fill(position_code)
        expect(code_box).to_have_value(position_code)

        name_box = self.dialog.get_by_label("Position name", exact=False)
        name_box.fill(data["position_name"])
        expect(name_box).to_have_value(data["position_name"])

        if data.get("position_type"):
            self.dialog.get_by_label(
                "Position type", exact=False
            ).select_option(label=data["position_type"])

        if data.get("description"):
            self.dialog.get_by_label(
                "Description", exact=False
            ).fill(data["description"])

        headcount_box = self.dialog.locator('input[type="number"]')
        headcount_box.fill(str(data["approved_headcount"]))
        expect(headcount_box).to_have_value(str(data["approved_headcount"]))

        if data.get("responsibilities"):
            self.dialog.get_by_label(
                "Responsibilities", exact=False
            ).fill(data["responsibilities"])

        return position_code

    def select_organization_assignment(self, data):
        """Select the organisation dropdowns that have a value in data."""
        if data.get("legal_entity"):
            self.dialog.get_by_label(
                "Legal entity", exact=False
            ).select_option(label=data["legal_entity"])

        if data.get("business_unit"):
            self.dialog.get_by_label(
                "Business unit", exact=False
            ).select_option(label=data["business_unit"])

        if data.get("location"):
            self.dialog.get_by_label(
                "Location", exact=False
            ).select_option(label=data["location"])

        if data.get("department"):
            department = self.dialog.locator("label").filter(
                has_text=re.compile(r"^Department", re.I)
            ).locator("select").first
            department.select_option(label=data["department"])

        if data.get("sub_department"):
            self.dialog.get_by_label(
                "Sub department", exact=False
            ).select_option(label=data["sub_department"])

        if data.get("designation"):
            designation = self.dialog.locator("label").filter(
                has_text=re.compile(r"^Designation", re.I)
            ).locator("select").first
            expect(designation).to_contain_text(data["designation"])
            designation.select_option(label=data["designation"])

        if data.get("grade"):
            self.dialog.get_by_label(
                "Grade / band", exact=False
            ).select_option(label=data["grade"])

        if data.get("cost_center"):
            self.dialog.get_by_label(
                "Cost center", exact=False
            ).select_option(label=data["cost_center"])

        if data.get("employment_type"):
            self.dialog.get_by_label(
                "Employment type", exact=False
            ).select_option(label=data["employment_type"])

    def select_reporting(self, data):
        """Add form only: the Edit form has no reporting fields."""
        def pick(label, name):
            box = self.dialog.get_by_role("combobox", name=label, exact=True)
            box.fill(name)
            option = self.page.get_by_role("option").filter(has_text=name).first
            expect(option).to_be_visible(timeout=15000)
            option.click()

        if data.get("primary_reports_to"):
            pick("Primary reports to", data["primary_reports_to"])
        for name in data.get("dotted_line_reports_to", []):
            pick("Dotted-line reports to", name)

    def fill_effective_dates(self, data):
        """Pick Effective to only when the data provides it."""
        if data.get("effective_to"):
            self.select_effective_to(data["effective_to"])

    def cancel_position(self):
        """Close the form without saving."""
        self.dialog.get_by_role(
            "button", name="Cancel", exact=True
        ).click()
        expect(self.dialog).not_to_be_visible()

    def submit_position(self):
        """Click Create position."""
        self.dialog.get_by_role(
            "button", name="Create position", exact=True
        ).click()

    def click_edit_button(self):
        """Click the Edit button on the Position details page."""
        edit_button = self.page.get_by_role(
            "button",
            name="Edit",
            exact=True
        )
        expect(edit_button).to_be_visible()
        expect(edit_button).to_be_enabled()
        edit_button.click()

    def search_position(self, text):
        """Type into the list search box."""
        self.page.get_by_role(
            "searchbox", name="Search", exact=True
        ).fill(text)

    def clear_search(self):
        """Empty the list search box."""
        search_box = self.page.get_by_role(
            "searchbox", name="Search", exact=True
        )
        search_box.fill("")

    def open_filters(self):
        """Open the Filters dialog and return it."""
        self.page.get_by_role(
            "button", name="Filter", exact=True
        ).click()
        return self.page.get_by_role(
            "dialog", name="Filters", exact=True
        )

    def apply_filters(self, filters):
        """Select the given filter values and click Done."""
        dialog = self.open_filters()

        field_names = (
            "Legal entity",
            "Business unit",
            "Location",
            "Department",
            "Sub department",
            "Designation",
            "Grade",
            "Status",
            "Vacancy",
            "Effective",
        )
        for field_name in field_names:
            value = filters.get(field_name)
            if value:
                dialog.get_by_label(
                    field_name, exact=False
                ).select_option(label=value)

        dialog.get_by_role(
            "button", name="Done", exact=True
        ).click()

    def clear_filters(self):
        """Reset all filters."""
        dialog = self.open_filters()
        dialog.get_by_role(
            "button", name="Clear all", exact=True
        ).click()
        dialog.get_by_role(
            "button", name="Done", exact=True
        ).click()

    def get_position_row(self, position_code):
        """Return the list row for a position code."""
        return self.page.get_by_role("row").filter(
            has=self.page.get_by_role(
                "link", name=position_code, exact=True
            )
        )

    def verify_position_row(self, position_code, position_name):
        """Check that the row shows the expected position name."""
        row = self.get_position_row(position_code)
        expect(row).to_be_visible()
        expect(
            row.get_by_role(
                "cell", name=position_name, exact=True
            )
        ).to_be_visible()

    def view_position(self, position_code):
        """Open a position in view mode."""
        self.page.get_by_role(
            "link", name=f"View {position_code}", exact=True
        ).click()

    def edit_position(self, position_code):
        """Open a position in edit mode."""
        self.page.get_by_role(
            "link", name=f"Edit {position_code}", exact=True
        ).click()

    def freeze_position(self):
        """Click the Freeze button."""
        self.page.get_by_role(
            "button", name="Freeze", exact=True
        ).click()

    def back_to_positions(self):
        """Go back to the Positions list."""
        self.page.get_by_role(
            "link", name="Positions", exact=True
        ).first.click()

    def next_page(self):
        """Go to the next page if the button is enabled."""
        button = self.page.get_by_role(
            "button", name="Next", exact=True
        )
        if button.is_enabled():
            button.click()

    def previous_page(self):
        """Go to the previous page if the button is enabled."""
        button = self.page.get_by_role(
            "button", name="Previous", exact=True
        )
        if button.is_enabled():
            button.click()

    def verify_position(self, position_code, position_name):
        """Open the list from the menu, search by code and check the saved row."""
        expect(self.dialog).not_to_be_visible()
        # Open the list through the menu, the same way the test does
        NavigationPage(self.page).positions()
        self.search_position(position_code)
        self.verify_position_row(position_code, position_name)

    def _select_on_page(self, label, value):
        """Wait for the dependent options to load, select, then confirm."""
        select = self.page.locator("label.field").filter(
            has=self.page.locator(
                "span.field__label",
                has_text=re.compile("^" + re.escape(label)),
            )
        ).locator("select")
        expect(select, f"{label} is disabled").to_be_enabled()
        option = select.locator("option", has_text=value)
        expect(option, f"{label}: '{value}' is not offered").to_have_count(1)
        select.select_option(label=value)
        expect(select.locator("option:checked")).to_have_text(value)

    def validate_dependency_errors(self, rules, legal_entity):
        """Check the warning for an unmapped legal entity, then switch to the mapped one."""
        for field, rule in rules.items():
            # select the legal entity with nothing mapped
            self._select_on_page("Legal entity", rule["unmapped_value"])
            warning = self.dialog.get_by_text(rule["message"], exact=True)
            if rule["expected"]:
                expect(warning, f"{field}: warning missing").to_be_visible()
            else:
                expect(warning, f"{field}: unexpected warning").to_be_hidden()

            # switch to the mapped legal entity (L001 - AED)
            self._select_on_page("Legal entity", legal_entity)
            expect(warning, f"{field}: warning did not clear").to_be_hidden()