from datetime import datetime
import re

from playwright.sync_api import Page, expect


class Positions:
    FIELD_LABELS = {
        "position_code": "Position code",
        "position_name": "Position name",
        "position_type": "Position type",
        "description": "Description",
        "approved_headcount": "Approved headcount",
        "responsibilities": "Responsibilities",
        "legal_entity": "Legal entity",
        "business_unit": "Business unit",
        "location": "Location",
        "department": "Department",
        "sub_department": "Sub department",
        "designation": "Designation",
        "grade": "Grade / band",
        "cost_center": "Cost center",
        "employment_type": "Employment type",
    }

    def __init__(self, page: Page):
        self.page = page
        self.dialog = page.get_by_role("dialog").filter(
            has=page.get_by_role("heading", name="Add position", exact=True)
        )

    def fill_position(self, data):
        self.add_position()
        position_code, position_name = self.fill_valid_data(data)
        self.submit_position()
        self.verify_position(position_code, position_name)

        return position_code, position_name

    def field_control(self, field_name):
        label = self.FIELD_LABELS[field_name]
        field_label = self.dialog.locator(".field__label").filter(
            has_text=re.compile(rf"^{re.escape(label)}(?:\s|\*|$)")
        ).first
        field = field_label.locator("xpath=..")
        return field.locator("input, select, textarea").first

    def validation_message(self, field_name):
        label = self.FIELD_LABELS[field_name]
        field_label = self.dialog.locator(".field__label").filter(
            has_text=re.compile(rf"^{re.escape(label)}(?:\s|\*|$)")
        ).first
        field = field_label.locator("xpath=..")
        return field.locator('[role="alert"], .field__error').first

    def native_validation_message(self, field_name):
        return self.field_control(field_name).evaluate(
            "field => field.validationMessage"
        )

    def set_field_value(self, field_name, value):
        control = self.field_control(field_name)
        if control.evaluate("field => field.tagName") == "SELECT":
            control.select_option(label=str(value))
        else:
            control.fill(str(value))

    def fill_valid_data(self, data, code_prefix=None):
        basic_information = dict(data["basic_information"])
        if code_prefix is not None:
            basic_information["position_code"] = code_prefix
        position_code = self.fill_basic_information(basic_information)
        self.select_organization_assignment(data["organization_assignment"])
        if data.get("reporting"):
            self.select_reporting(data["reporting"])
        if data.get("effective_dates"):
            self.fill_effective_dates(data["effective_dates"])
        return position_code, basic_information["position_name"]

    def add_position(self):
        self.page.get_by_role(
            "button", name="Add position", exact=True
        ).click()

    def fill_basic_information(self, data):
        position_code = (
            f"{data['position_code']}"
            f"{datetime.now():%y%m%d%H%M%S%f}"
        )

        code_box = self.dialog.get_by_label("Position code", exact=False)
        code_box.fill(position_code)
        expect(code_box).to_have_value(position_code)

        self.dialog.get_by_label(
            "Position name", exact=False
        ).fill(data["position_name"])

        if data.get("position_type"):
            self.dialog.get_by_label(
                "Position type", exact=False
            ).select_option(label=data["position_type"])

        if data.get("description"):
            self.dialog.get_by_label(
                "Description", exact=False
            ).fill(data["description"])

        self.dialog.get_by_label(
            "Approved headcount", exact=False
        ).fill(str(data["approved_headcount"]))

        if data.get("responsibilities"):
            self.dialog.get_by_label(
                "Responsibilities", exact=False
            ).fill(data["responsibilities"])

        return position_code

    def select_organization_assignment(self, data):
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
                has_text="Department"
            ).locator("select").first
            department.select_option(label=data["department"])

        if data.get("sub_department"):
            self.dialog.get_by_label(
                "Sub department", exact=False
            ).select_option(label=data["sub_department"])

        if data.get("designation"):
            designation = self.dialog.locator("label").filter(
                has_text="Designation"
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
        if data.get("primary_reports_to"):
            self.dialog.get_by_role(
                "combobox", name="Primary reports to"
            ).fill(data["primary_reports_to"])

        if data.get("dotted_line_reports_to"):
            for position in data["dotted_line_reports_to"]:
                self.dialog.get_by_role(
                    "combobox", name="Dotted-line reports to"
                ).fill(position)

    def fill_effective_dates(self, data):
        if data.get("effective_to"):
            trigger = self.dialog.locator(".field").filter(
                has=self.page.locator("label", has_text="Effective to")
            ).locator("button.date-field__trigger")
            trigger.scroll_into_view_if_needed()
            trigger.click()

    def cancel_position(self):
        self.dialog.get_by_role(
            "button", name="Cancel", exact=True
        ).first.click()
        expect(self.dialog).not_to_be_visible()

    def update_position(self, data):
        basic_information = data["basic_information"]

        self.page.get_by_label(
            "Position name", exact=False
        ).fill(basic_information["position_name"])

        if basic_information.get("position_type"):
            self.page.get_by_label(
                "Position type", exact=False
            ).select_option(label=basic_information["position_type"])

        if basic_information.get("description"):
            self.page.get_by_label(
                "Description", exact=False
            ).fill(basic_information["description"])

        if basic_information.get("approved_headcount"):
            self.page.get_by_label(
                "Approved headcount", exact=False
            ).fill(str(basic_information["approved_headcount"]))

        if basic_information.get("responsibilities"):
            self.page.get_by_label(
                "Responsibilities", exact=False
            ).fill(basic_information["responsibilities"])

        if data.get("organization_assignment"):
            for field_name, key in (
                ("Legal entity", "legal_entity"),
                ("Business unit", "business_unit"),
                ("Location", "location"),
                ("Sub department", "sub_department"),
                ("Grade / band", "grade"),
                ("Cost center", "cost_center"),
                ("Employment type", "employment_type"),
            ):
                value = data["organization_assignment"].get(key)
                if value:
                    self.page.get_by_label(
                        field_name, exact=False
                    ).select_option(label=value)

            if data["organization_assignment"].get("department"):
                department = self.page.locator("label").filter(
                    has_text="Department"
                ).locator("select").first
                department.select_option(
                    label=data["organization_assignment"]["department"]
                )

            if data["organization_assignment"].get("designation"):
                designation = self.page.locator("label").filter(
                    has_text="Designation"
                ).locator("select").first
                designation.select_option(
                    label=data["organization_assignment"]["designation"]
                )

        self.page.get_by_role(
            "button", name="Save changes", exact=True
        ).click()

    def submit_position(self):
        self.dialog.get_by_role(
            "button", name="Create position", exact=True
        ).click()

    def search_position(self, text):
        search_box = self.page.get_by_role(
            "searchbox", name="Search", exact=True
        )
        search_box.fill(text)
        search_box.press("Enter")

    def clear_search(self):
        search_box = self.page.get_by_role(
            "searchbox", name="Search", exact=True
        )
        search_box.fill("")

    def open_filters(self):
        self.page.get_by_role(
            "button", name="Filter", exact=True
        ).click()
        return self.page.get_by_role(
            "dialog", name="Filters", exact=True
        )

    def apply_filters(self, filters):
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
        dialog = self.open_filters()
        dialog.get_by_role(
            "button", name="Clear all", exact=True
        ).click()
        dialog.get_by_role(
            "button", name="Done", exact=True
        ).click()

    def get_position_row(self, position_code):
        return self.page.get_by_role("row").filter(
            has=self.page.get_by_role(
                "link", name=position_code, exact=True
            )
        )

    def verify_position_row(self, position_code, position_name):
        row = self.get_position_row(position_code)
        expect(row).to_be_visible()
        expect(
            row.get_by_role(
                "cell", name=position_name, exact=True
            )
        ).to_be_visible()

    def view_position(self, position_code):
        self.page.get_by_role(
            "link", name=f"View {position_code}", exact=True
        ).click()

    def edit_position(self, position_code):
        self.page.get_by_role(
            "link", name=f"Edit {position_code}", exact=True
        ).click()

    def open_position_edit_page(self, position_id):
        self.page.goto(
            f"{self.page.url.split('/company/organization-structure/positions')[0]}"
            f"/company/organization-structure/positions/{position_id}/edit"
        )

    def open_position_detail_page(self, position_id):
        self.page.goto(
            f"{self.page.url.split('/company/organization-structure/positions')[0]}"
            f"/company/organization-structure/positions/{position_id}"
        )

    def freeze_position(self):
        self.page.get_by_role(
            "button", name="Freeze", exact=True
        ).click()

    def back_to_positions(self):
        self.page.get_by_role(
            "link", name="Positions", exact=True
        ).first.click()

    def next_page(self):
        button = self.page.get_by_role(
            "button", name="Next", exact=True
        )
        if button.is_enabled():
            button.click()

    def previous_page(self):
        button = self.page.get_by_role(
            "button", name="Previous", exact=True
        )
        if button.is_enabled():
            button.click()

    def verify_position(self, position_code, position_name):
        expect(self.dialog).not_to_be_visible()
        origin = self.page.url.split(
            "/company/organization-structure/positions",
            1,
        )[0]
        self.page.goto(
            f"{origin}/company/organization-structure/positions"
        )
        expect(self.page.get_by_role("row").nth(1)).to_be_visible()
        self.search_position(position_code)
        self.verify_position_row(position_code, position_name)
