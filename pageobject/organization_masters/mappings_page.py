import re
from datetime import datetime, timedelta

from playwright.sync_api import Page, expect
from pageobject.list_search import ListSearch
from pageobject.date_picker import DatePicker


class OrganizationMasterMappings:
    """The "Mappings" side panel of a master record (Business unit, Department, Location, Designation, Grade).

    The panel has one section per related master. A section is either
      - editable: search box, checkboxes, a "Save <section>" button   -> map_record() / unmap_record()
      - read only: chips of the records already mapped (or "Not mapped yet.") -> assert_mapped() / assert_nothing_mapped()
    Sections are found by their heading, so the same methods work for every master.
    """

    def __init__(self, page: Page):
        self.page = page
        self.drawer = page.get_by_role("dialog", name="Mappings").last
        self.toast = page.locator(".toaster .toast__text")
        self.date_picker = DatePicker(page)
        # Shared list search (works for both search designs)
        self.list_search = ListSearch(page)


    # ------------------------------------------------------------------
    # Open / close
    # ------------------------------------------------------------------

    def open_for(self, record_code):
        """On a master's list page: find the record by its unique code and open its Mappings panel."""
        # Search by code: names repeat across runs, the code never does
        self.list_search.search(record_code)
        row = self.page.get_by_role("row").filter(
            has_text=record_code)
        expect(row).to_be_visible()

        row.get_by_role("button", name=re.compile(rf"^Mappings(?: of)? {re.escape(record_code)}$")).click()
        expect(self.drawer).to_be_visible()

    def close(self):
        self.drawer.get_by_role("button", name="Close").click()
        expect(self.drawer).not_to_be_visible()

    # ------------------------------------------------------------------
    # Sections
    # ------------------------------------------------------------------

    def section(self, title):
        """One section of the panel, found by its heading, e.g. "Business units"."""
        section = self.drawer.locator("section.map-section").filter(
            has=self.page.get_by_role("heading", name=title, exact=True))
        expect(section).to_be_visible()
        return section

    def _selected_count(self, section):
        """The 'N of M selected' counter of an editable section, as the number N."""
        text = section.locator(".map-section__count").inner_text()
        return int(re.match(r"(\d+) of", text).group(1))

    # ------------------------------------------------------------------
    # Editable section: map / unmap a record, save, assert
    # ------------------------------------------------------------------

    def map_record(self, title, record_code, toast_text):
        """Tick the record in the section, save, and assert the toast and the selected count."""
        self._set_mapping(title, record_code, toast_text, mapped=True)

    def unmap_record(self, title, record_code, toast_text):
        """Untick the record in the section, save, and assert the toast and the selected count."""
        self._set_mapping(title, record_code, toast_text, mapped=False)

    def assert_no_match_for_past_effective_from(self, title, record_code):
        """A past effective-from date must exclude the business unit from mapping search results."""
        section = self.section(title)
        today = datetime.now().date()
        past_date = today - timedelta(days=1)
        self.date_picker.select_date(
            "Mapping effective from",
            "today",
            use_date_picker=False,
            json_value=past_date.isoformat(),
            scope=section,
        )

        search = section.get_by_role("searchbox", name=f"Search {title.lower()}")
        search.fill(record_code)
        expect(section.get_by_text("No matches.", exact=True)).to_be_visible()

        search.fill("")
        self.date_picker.select_date(
            "Mapping effective from",
            "today",
            use_date_picker=True,
            json_value=past_date.isoformat(),
            scope=section,
        )

    def _set_mapping(self, title, record_code, toast_text, mapped):
        """Shared by map_record / unmap_record: only the wanted checkbox state and the count change differ."""
        section = self.section(title)

        # "Mapping effective from" is pre-filled with today; make sure it holds a date
        expect(section.locator("button.date-field__trigger")).to_have_text(re.compile(r"\d{2}-\d{2}-\d{4}"))

        selected_before = self._selected_count(section)

        # Search by code so the record is on the first page of the list
        section.get_by_role("searchbox", name=f"Search {title.lower()}").fill(record_code)
        row = section.get_by_role("listitem").filter(has=self.page.get_by_text(record_code, exact=True))
        expect(row).to_be_visible()

        # Before the change the box must be in the opposite state (this also proves an earlier mapping was saved)
        checkbox = row.get_by_role("checkbox")
        expect(checkbox).to_be_checked(checked=not mapped)
        checkbox.set_checked(mapped)
        expect(checkbox).to_be_checked(checked=mapped)

        # The same toast text appears for every record of this section, so an old toast
        # must be gone first, otherwise it could satisfy the assertion below
        expect(self.toast.filter(has_text=toast_text)).to_have_count(0, timeout=10_000)

        section.get_by_role("button", name=f"Save {title.lower()}", exact=True).click()
        saved = self.toast.filter(has_text=toast_text)
        expect(saved).to_be_visible()
        saved.locator("xpath=..").get_by_role("button", name="Dismiss").click()

        # Saved: the section has one more (map) or one less (unmap) selected record
        selected_after = selected_before + 1 if mapped else selected_before - 1
        expect(section.locator(".map-section__count")).to_have_text(
            re.compile(rf"^{selected_after} of \d+ selected$"))

    # ------------------------------------------------------------------
    # Read-only section: the mapped record must be listed (or the section must be empty)
    # ------------------------------------------------------------------

    def assert_mapped(self, title, record_code):
        """The read-only section lists the record (shown as a chip: code + name)."""
        section = self.section(title)
        chip = section.locator(".map-chips li").filter(has=self.page.get_by_text(record_code, exact=True))
        expect(chip).to_be_visible()

    def assert_nothing_mapped(self, title):
        """The read-only section shows "Not mapped yet." (no chip at all)."""
        section = self.section(title)
        expect(section.get_by_text("Not mapped yet.")).to_be_visible()
        expect(section.locator(".map-chips li")).to_have_count(0)