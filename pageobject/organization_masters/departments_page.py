from pageobject.organization_masters.base_master_page import BaseMasterPage


class Departments(BaseMasterPage):
    """Departments screen: only the common fields, so nothing to add to the base flow."""

    LABEL = "department"

    def fill_department(self, data):
        """Same method name the tests already call. Returns (code, name)."""
        return self.create(data)