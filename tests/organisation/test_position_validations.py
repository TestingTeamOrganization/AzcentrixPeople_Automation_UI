import pytest
from playwright.sync_api import expect

from pageobject.navigation.navigation_page import NavigationPage
from pageobject.organization_structure.positions_page import Positions


@pytest.mark.regression
def test_create_position_shows_required_field_validations(
    shared_browser_instance,
):
    page = shared_browser_instance
    NavigationPage(page).positions()
    expect(page.get_by_role("row")).not_to_have_count(0)
    url_before_submit = page.url
    rows_before_submit = page.get_by_role("row").count()

    positions = Positions(page)
    positions.add_position()
    positions.submit_position()

    expect(positions.dialog).to_be_visible()
    expect(page).to_have_url(url_before_submit)
    expect(page.get_by_role("row")).to_have_count(rows_before_submit)

    invalid_fields = positions.dialog.locator('[aria-invalid="true"]')
    expect(invalid_fields).not_to_have_count(0)

    validation_details = invalid_fields.evaluate_all(
        """fields => fields.map(field => {
            const label = field.labels?.[0] || field.closest("label");
            const errorIds = (field.getAttribute("aria-describedby") || "")
                .split(/\\s+/)
                .filter(Boolean);
            const errors = errorIds
                .map(id => document.getElementById(id))
                .filter(Boolean);
            const fieldContainer = field.closest(".field");
            if (!errors.length && fieldContainer) {
                errors.push(...fieldContainer.querySelectorAll(
                    '[role="alert"], .field__error'
                ));
            }

            return {
                field: fieldContainer?.querySelector(".field__label")
                    ?.innerText.replace("*", "").trim() || label?.innerText.trim(),
                required: Boolean(
                    field.required ||
                    label?.querySelector(".field__required") ||
                    label?.innerText.includes("*")
                ),
                messages: errors.map(error => ({
                    text: error.innerText.trim(),
                    visible: error.getClientRects().length > 0
                })).filter(error => error.text)
            };
        })
        """
    )

    assert validation_details, "No invalid fields were reported"
    for details in validation_details:
        assert details["required"], (
            "A validation error was reported for a field not marked mandatory"
        )
        assert details["messages"], (
            "A mandatory field is invalid but has no associated validation message"
        )
        assert all(message["visible"] for message in details["messages"]), (
            "A mandatory field's validation message is not visible"
        )
        for message in details["messages"]:
            print(f"{details['field']}: {message['text']}")

    top_level_errors = positions.dialog.locator(
        '[role="alert"]'
    ).evaluate_all(
        """alerts => alerts
            .filter(alert => !alert.closest(".field"))
            .map(alert => ({
                text: alert.innerText.trim(),
                top: alert.getBoundingClientRect().top,
                visible: alert.getClientRects().length > 0
            }))
            .filter(alert => alert.text)"""
    )
    assert top_level_errors, "No top-level form validation summary was displayed"
    assert any(error["visible"] for error in top_level_errors), (
        "The top-level form validation summary is not visible"
    )
    for error in top_level_errors:
        print(f"Form summary: {error['text']}")

    first_invalid_field_top = invalid_fields.first.evaluate(
        "(field) => field.getBoundingClientRect().top"
    )
    assert any(
        error["visible"] and error["top"] < first_invalid_field_top
        for error in top_level_errors
    ), "The top-level validation summary is not above the form fields"
