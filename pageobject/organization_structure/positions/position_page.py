"""Positions page object. Start on the signed-in Positions listing."""
import re

from playwright.sync_api import Page, expect


class Positions:
    FIELDS = {"position_code": "Position code", "position_name": "Position name"}

    def __init__(self, page: Page):
        self.page = page
        self.dialog = page.get_by_role("dialog", name="Add position", exact=True)

    def fill_position(self, data):
        """Run validation. Only an explicit create=true enables the final save."""
        self.page.pause()
        basic = data.get("basic_information", data)
        create = data.get("create", False)
        if type(create) is not bool:
            raise ValueError("create must be a JSON boolean")
        self.add_position()
        self.fill_basic_information(basic)
        # Keep required organization fields blank for the validation click.
        self.submit_position()
        self.verify_required_fields(basic)
        code = basic["position_code"]["value"]
        if create:
            self.fill_description(basic.get("description", ""))
            self.fill_organization_assignment(data["organization_assignment"])
            # Use the preselected Effective from date and default headcount.
            self.submit_position()
            self.verify_form_submission(code, basic["position_name"]["value"])
        return code

    def add_position(self):
        self.page.get_by_role("button", name="Add position", exact=True).click()
        expect(self.dialog).to_be_visible()

    def _textbox(self, label):
        return self.dialog.get_by_role("textbox", name=re.compile(r"^" + re.escape(label) + r"\s*\*?$", re.I))

    def fill_basic_information(self, data):
        for key, label in self.FIELDS.items():
            item = data[key]
            if type(item["check_alert"]) is not bool:
                raise ValueError(f"{key}.check_alert must be true or false")
            if not item["value"].strip() or not item["message"].strip():
                raise ValueError(f"{key} needs a value and an alert message")
            value = "" if item["check_alert"] else item["value"]
            field = self._textbox(label)
            field.fill(value)
            expect(field).to_have_value(value)

    def submit_position(self):
        self.dialog.get_by_role("button", name="Create position", exact=True).click()

    def verify_required_fields(self, data):
        expect(self.dialog).to_be_visible()
        pending = [key for key in self.FIELDS if data[key]["check_alert"]]
        alerts = {key: self.dialog.get_by_text(data[key]["message"], exact=True)
                  for key in self.FIELDS}
        for key, alert in alerts.items():
            if key in pending:
                expect(alert).to_be_visible()
            else:
                expect(alert).to_be_hidden()

        for index, key in enumerate(pending):
            field = self._textbox(self.FIELDS[key])
            field.fill(data[key]["value"])
            expect(field).to_have_value(data[key]["value"])
            expect(alerts[key]).to_be_hidden()
            for other in pending[index + 1:]:
                expect(alerts[other]).to_be_visible()

        for key, label in self.FIELDS.items():
            expect(self._textbox(label)).to_have_value(data[key]["value"])
            expect(alerts[key]).to_be_hidden()

    def fill_description(self, description):
        self._textbox("Description").fill(description)

    def _select(self, label, option):
        if not option.strip():
            raise ValueError(f"Provide the full option label for {label}")
        field = self.dialog.get_by_role("combobox", name=re.compile("^" + re.escape(label), re.I))
        expect(field).to_be_enabled()
        field.select_option(label=option)
        expect(field.locator("option:checked")).to_have_text(option)

    def select_legal_entity(self, value):
        self._select("Legal entity", value)

    def select_department(self, value):
        self._select("Department", value)

    def select_designation(self, value):
        self._select("Designation", value)

    def fill_organization_assignment(self, data):
        self.select_legal_entity(data["legal_entity"])
        if data.get("business_unit"):
            self._select("Business unit", data["business_unit"])
        if data.get("location"):
            self._select("Location", data["location"])
        self.select_department(data["department"])
        if data.get("sub_department"):
            self._select("Sub department", data["sub_department"])
        self.select_designation(data["designation"])

    def verify_form_submission(self, code, name):
        expect(self.dialog).to_be_hidden()
        row = self.page.get_by_role("row").filter(
            has=self.page.get_by_role("cell", name=code, exact=True)
        )
        expect(row.get_by_role("cell", name=name, exact=True)).to_be_visible()


# Support either naming convention in existing imports.
Position = Positions
