import calendar as cal
from datetime import datetime
import re

from playwright.sync_api import Page, expect


class Positions:
    FIELDS = {"position_code": "Position code", "position_name": "Position name"}

    def __init__(self, page: Page):
        self.page = page
        self.dialog = page.get_by_role("dialog").filter(
            has=page.get_by_role("heading", name="Add position", exact=True)
        )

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
        return self.dialog.get_by_role(
            "textbox",
            name=re.compile(r"^" + re.escape(label) + r"\s*\*?$", re.I),
        )

    def position_creation_validation(self, data):
        """Validate an empty Add form, check assignment errors, create, then Edit optional fields."""
        validation = data["validation"]
        mandatory = data["mandatory_fields"]
        self.page.pause()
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


        code = f"{mandatory['position_code']}{datetime.now():%y%m%d%H%M%S%f}"[:30]
        name = mandatory["position_name"]
        code_field = self._textbox("Position code")
        name_field = self._textbox("Position name")
        code_field.fill(code)
        name_field.fill(name)
        expect(code_field).to_have_value(code)
        expect(name_field).to_have_value(name)

        headcount = self.dialog.locator('input[type="number"]')
        headcount.fill(str(mandatory["approved_headcount"]))
        expect(headcount).to_have_value(str(mandatory["approved_headcount"]))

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
        self._pick_date("Effective from", value)

    def select_effective_to(self, value):
        self._pick_date("Effective to", value)

    def _pick_date(self, label, value):
        """value: 'today', 'month_end' or a date like '15 January 2027'."""
        today = datetime.today()
        if value == "today":
            target = today
        elif value == "month_end":
            target = today.replace(day=cal.monthrange(today.year, today.month)[1])
        else:
            target = datetime.strptime(value, "%d %B %Y")

        trigger = self.page.locator(".field").filter(
            has=self.page.locator("label", has_text=label)
        ).locator("button.date-field__trigger")
        calendar = self.page.get_by_role(
            "dialog", name=f"{label} calendar", exact=True
        )

        # The first click doesn't always open the calendar.
        # Scroll first: a scroll that happens during the click closes the calendar.
        trigger.evaluate("el => el.scrollIntoView({block: 'center'})")
        self.page.wait_for_timeout(500)  # let the scroll finish
        trigger.press("Enter")
        expect(calendar).to_be_visible()

        # Move month by month until the target month is shown.
        wanted = target.year * 12 + target.month
        for _ in range(120):
            iso = calendar.locator("[data-iso]").nth(10).get_attribute("data-iso")
            shown = int(iso[:4]) * 12 + int(iso[5:7])
            if shown == wanted:
                break
            step = "Next month" if wanted > shown else "Previous month"
            calendar.get_by_role("button", name=step, exact=True).click()

        calendar.locator(f'[data-iso="{target:%Y-%m-%d}"]').click()
        expect(trigger).to_contain_text(target.strftime("%d-%m-%Y"))
    def edit_optional_fields(self, data, assignment):
        """Open Edit, fill the optional fields in dependency order, and save."""
        self.page.get_by_role("button", name="Edit", exact=True).click()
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
        self.page.get_by_role(
            "button", name="Add position", exact=True
        ).click()

    def fill_basic_information(self, data):
        position_code = (
            f"{data['position_code']}"
            f"{datetime.now():%y%m%d%H%M%S}"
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
        if data.get("effective_to"):
            trigger = self.dialog.locator(".field").filter(
                has=self.page.locator("label", has_text="Effective to")
            ).locator("button.date-field__trigger")
            trigger.scroll_into_view_if_needed()
            trigger.click()

    def cancel_position(self):
        self.dialog.get_by_role(
            "button", name="Cancel", exact=True
        ).click()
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
        self.page.get_by_role(
            "searchbox", name="Search", exact=True
        ).fill(text)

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