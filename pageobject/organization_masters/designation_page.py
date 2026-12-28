from pageobject.organization_masters.base_master_page import BaseMasterPage


class Designations(BaseMasterPage):
    """Designations screen. "manual_code": false in the JSON lets the application generate the code."""

    LABEL = "designation"

    def fill_designation(self, data):
        """Same method name the tests already call. Returns (code, name)."""
        return self.create(data)