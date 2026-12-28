from pageobject.organization_masters.base_master_page import BaseMasterPage


class EmploymentTypes(BaseMasterPage):
    """Employment Types screen: common fields + Effective to + Short name column."""

    LABEL = "employment type"
    HAS_EFFECTIVE_TO = True
    SHORT_NAME_COLUMN = False

    def fill_employment_type(self, data):
        """Same method name the tests already call. Returns (code, name)."""
        return self.create(data)