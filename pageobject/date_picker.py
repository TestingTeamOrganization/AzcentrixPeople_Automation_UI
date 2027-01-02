import calendar as cal
from datetime import date, datetime

from playwright.sync_api import Locator, Page, expect


class DatePicker:
    def __init__(self, page: Page):
        self.page = page

    def select_date(
        self,
        label: str,
        value: str,
        use_date_picker: bool = True,
        json_value: str | None = None,
        scope: Locator | None = None,
    ) -> None:
        """
        label: 'Effective from' or 'Effective to'
        value: picker value such as 'today' or 'month_end'
        use_date_picker: true uses value; false uses json_value
        json_value: explicit JSON date, used when use_date_picker is false
        scope: optional container when the page has repeated date labels
        """
        if not isinstance(use_date_picker, bool):
            raise TypeError("use_date_picker must be a boolean")
        selected_value = value if use_date_picker else json_value
        if selected_value is None:
            raise ValueError("json_value is required when use_date_picker is false")
        target = self.parse_date(selected_value)

        container = scope if scope is not None else self.page
        trigger = container.locator(".field").filter(
            has=self.page.locator("label", has_text=label)
        ).locator("button.date-field__trigger")
        calendar = self.page.get_by_role(
            "dialog", name=f"{label} calendar", exact=True
        )

        # Open date picker. A click doesn't always open it, and scrolling
        # during the click closes it, so scroll first and press Enter.
        trigger.evaluate("el => el.scrollIntoView({block: 'center'})")
        self.page.wait_for_timeout(500)
        trigger.press("Enter")
        expect(calendar).to_be_visible()

        if use_date_picker and selected_value == "today":
            calendar.get_by_role("button", name="Today", exact=True).click()
            expect(calendar).to_be_hidden()
            expect(trigger).to_contain_text(f"{target:%d-%m-%Y}")
            return

        # Navigate to the required month
        title = calendar.locator(".datepicker__title")
        expect(title).not_to_be_empty()
        shown = datetime.strptime(title.inner_text().strip(), "%B %Y")
        diff = (target.year - shown.year) * 12 + (target.month - shown.month)
        step = "Next month" if diff > 0 else "Previous month"

        for _ in range(abs(diff)):
            calendar.get_by_role("button", name=step, exact=True).click()

        expect(title).to_have_text(f"{target:%B %Y}")

        # Select date
        day_button = calendar.locator(f'button[data-iso="{target:%Y-%m-%d}"]')
        expect(day_button).to_be_enabled()
        day_button.click()

        # Verify
        expect(calendar).to_be_hidden()
        expect(trigger).to_contain_text(f"{target:%d-%m-%Y}")

    @staticmethod
    def parse_date(value: str) -> date:
        today = date.today()
        if value == "today":
            return today
        if value == "month_end":
            return today.replace(day=cal.monthrange(today.year, today.month)[1])
        for fmt in ("%d %B %Y", "%Y-%m-%d", "%d-%m-%Y"):
            try:
                return datetime.strptime(value, fmt).date()
            except ValueError:
                pass
        raise ValueError(f"Unsupported date: {value!r}")