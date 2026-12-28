from pageobject.organization_masters.base_master_page import BaseMasterPage


class WorkerCategories(BaseMasterPage):
    """Worker Categories screen: common fields + Effective to + Short name column."""

    LABEL = "worker category"
    HAS_EFFECTIVE_TO = True
    SHORT_NAME_COLUMN = False

    def fill_worker_category(self, data):
        """Same method name the tests already call. Returns (code, name)."""
        return self.create(data)