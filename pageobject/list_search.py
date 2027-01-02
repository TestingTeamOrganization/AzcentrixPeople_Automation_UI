import re

from playwright.sync_api import Page


class ListSearch:
    """Type into the search box of any master list screen (the screens have two different search designs)."""

    def __init__(self, page: Page):
        self.page = page
        # Design 1 (Locations, Designations): a search box that is always on screen
        self.field = page.get_by_role("searchbox", name=re.compile(r"^Search"))
        # Design 2 (Departments): a magnifier button that opens the search box, e.g. "Search departments"
        self.toggle = page.get_by_role("button", name=re.compile(r"^Search(?:\s|$)"))

    def search(self, text):
        """Search the list by text, whichever design the screen uses."""
        # Wait until the screen has drawn one of the two; a bare count() right after navigation is 0
        self.field.or_(self.toggle).first.wait_for()
        # Only the collapsed design needs the button clicked first
        if not self.field.count():
            self.toggle.click()
        # Type the text into the search box
        self.field.fill(text)