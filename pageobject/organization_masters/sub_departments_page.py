from playwright.sync_api import expect

from pageobject.organization_masters.base_master_page import BaseMasterPage


class SubDepartments(BaseMasterPage):
    """Sub Departments screen: common fields + the parent department."""

    LABEL = "sub department"
    REQUIRED_FIELDS = (("textbox", "Name"), ("combobox", "Department"))

    def fill_sub_department(self, data):
        """Same method name the tests already call. Returns (code, name)."""
        return self.create(data)

    def fill_extra_fields(self, data):
        # Parent department is an option such as "DEP-001 - IT Support"
        self._select_label(
            self.dialog.get_by_role("combobox", name="Department", exact=True), data["department"])

    def verify_extra_columns(self, row, data):
        # The list shows the parent department's name: "DEP-001 - IT Support" -> "IT Support"
        expect(row.get_by_role("cell", name=data["department"].split(" - ", 1)[1], exact=True)).to_be_visible()