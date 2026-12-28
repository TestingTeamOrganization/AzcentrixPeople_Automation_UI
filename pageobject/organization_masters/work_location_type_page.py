from pageobject.organization_masters.base_master_page import BaseMasterPage


class WorkLocationTypes(BaseMasterPage):
    """Work Location Types screen: common fields + Effective to (no short name)."""

    LABEL = "work location type"
    HAS_EFFECTIVE_TO = True

    def fill_work_location_type(self, data):
        """Same method name the tests already call. Returns (code, name)."""
        return self.create(data)