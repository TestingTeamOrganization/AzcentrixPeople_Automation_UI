import json

import pytest

from pageobject.navigation.navigation_page import NavigationPage
from pageobject.organization_masters.business_unit_page import BusinessUnits
from pageobject.organization_masters.cost_centre_page import CostCenters
from pageobject.organization_masters.departments_page import Departments
from pageobject.organization_masters.designation_page import Designations
from pageobject.organization_masters.employment_type import EmploymentTypes
from pageobject.organization_masters.grades_bands_page import Grades
from pageobject.organization_masters.locations_page import Locations
from pageobject.organization_masters.mappings_page import OrganizationMasterMappings
from pageobject.organization_masters.sub_departments_page import SubDepartments
from pageobject.organization_masters.work_categories_page import WorkerCategories
from pageobject.organization_masters.work_location_type_page import WorkLocationTypes
from pageobject.organization_masters.deactivation_page import MasterDeactivation

# Run order matters: the creation tests come first and the mapping tests use the records they created.
# Run the whole file in one go (do not split it across xdist workers).


# ----------------------------------------------------------------------
# Helpers shared by every organization master test
# ----------------------------------------------------------------------

def _load_first(data_dir, file_name, list_key):
    """Read data/organization_master_data/<file_name> and return the first entry under list_key."""
    path = data_dir / "organization_master_data" / file_name
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)[list_key][0]


def _load_mappings(data_dir):
    """Read data/organization_master_data/mappings.json (which sections to map / check for each master)."""
    path = data_dir / "organization_master_data" / "mappings.json"
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def _load_deactivation(data_dir):
    """Read data/organization_master_data/deactivation.json (reason + what the dialog must show per master)."""
    path = data_dir / "organization_master_data" / "deactivation.json"
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _check_saved(created_records, key, code, name, basic_information, label):
    """Sanity-check what the page object returned, then remember the record for the mapping tests.

    The real assertions (toast, closed form, row in the list, extra columns) are in the page object.
    """
    assert code, f"{label} code was not returned"

    # An auto-generated code (manual_code: false) has no prefix to compare
    if basic_information.get("manual_code", True):
        assert code.startswith(basic_information[f"{key}_code"]), \
            f"Generated {label} code does not match the JSON prefix"

    assert name == basic_information[f"{key}_name"], \
        f"Returned {label} name does not match the JSON"

    created_records[key] = (code, name)
    print(f"{label} created and verified successfully: {code} / {name}")


def _create_master(page, data_dir, created_records, key, label, json_file, list_key, open_screen, page_object, fill):
    """The same steps for every master: load JSON, open the screen, create, verify, remember."""
    data = _load_first(data_dir, json_file, list_key)

    open_screen(NavigationPage(page))
    master = page_object(page)
    master.verify_empty_form_validation()
    code, name = getattr(master, fill)(data)

    _check_saved(created_records, key, code, name, data["basic_information"], label)


def _map_master(page, data_dir, created_records, key, open_screen):
    """Open <key>'s Mappings panel; map the sections listed in mappings.json, then check the read-only ones."""
    plan = _load_mappings(data_dir)[key]

    # Every record named in the plan, and the record being opened, must have been created earlier in this run
    needed = [key] + [step["record"] for step in plan["map"] + plan["show"]]
    missing = [name for name in needed if name not in created_records]
    if missing:
        pytest.skip(f"Not created in this run, so nothing to map: {', '.join(missing)}")

    open_screen(NavigationPage(page))
    mappings = OrganizationMasterMappings(page)
    mappings.open_for(created_records[key][0])

    # Editable sections: tick, save, assert the toast
    for step in plan["map"]:
        if key == "department" and step["section"] == "Business units":
            mappings.assert_no_match_for_past_effective_from(
                step["section"], created_records[step["record"]][0])
        mappings.map_record(step["section"], created_records[step["record"]][0], step["toast"])

    # Read-only sections: the mapped record must be listed
    for step in plan["show"]:
        mappings.assert_mapped(step["section"], created_records[step["record"]][0])

    mappings.close()


def _deactivate_master(page, data_dir, created_records, key, open_screen):
    """Deactivate the record created earlier in this run; masters with mappings are unmapped first.

    Every master:  status Active -> open dialog (record id shown) -> deactivate -> toast -> status Inactive.
    With mappings: the dialog first refuses and shows the mapping count -> Cancel -> unmap each section
                   (the same sections mappings.json mapped) -> then deactivate.
    """
    rules = _load_deactivation(data_dir)
    master_rules = rules.get(key, {})                          # masters without mappings have no entry
    unmap_steps = _load_mappings(data_dir).get(key, {}).get("map", [])
    mapped_count = master_rules.get("mapped_count", 0)

    needed = [key] + [step["record"] for step in unmap_steps]
    missing = [name for name in needed if name not in created_records]
    if missing:
        pytest.skip(f"Not created in this run, so nothing to deactivate: {', '.join(missing)}")

    code = created_records[key][0]
    open_screen(NavigationPage(page))
    deactivation = MasterDeactivation(page)

    # Before: the record is Active
    deactivation.assert_status(code, "Active")
    deactivation.open_dialog(code)

    if mapped_count:
        # Mappings exist: deactivate is refused and the dialog shows how many
        deactivation.assert_blocked_by_mappings(rules["reason"], mapped_count)

        # Unmap every section, then the read-only sections that must now be empty
        mappings = OrganizationMasterMappings(page)
        mappings.open_for(code)
        for step in unmap_steps:
            mappings.unmap_record(step["section"], created_records[step["record"]][0], step["toast"])
        for title in master_rules["expect_empty"]:
            mappings.assert_nothing_mapped(title)
        mappings.close()

        deactivation.open_dialog(code)

    # No mappings left (or never had any): deactivation goes through
    deactivation.deactivate(rules["reason"])

    # After: the record is Inactive
    deactivation.assert_status(code, "Inactive")


# ----------------------------------------------------------------------
# Fixtures
# ----------------------------------------------------------------------

@pytest.fixture(scope="module")
def created_records():
    """key -> (code, name) of every record created in this module; filled by the creation tests."""
    return {}


@pytest.fixture(autouse=True)
def _close_open_panel(shared_browser_instance):
    """The browser is shared, so a panel left open by a failed test must not block the next one."""
    yield
    close = shared_browser_instance.get_by_role("dialog").get_by_role("button", name="Close")
    try:
        if close.count():
            close.first.click()
    except Exception:  # noqa: BLE001 - cleanup only, never hide the real failure
        pass


# ----------------------------------------------------------------------
# One test per organization master screen: create it and verify it
# ----------------------------------------------------------------------

@pytest.mark.smoke
@pytest.mark.regression
def test_create_business_unit(shared_browser_instance, data_dir, created_records):
    _create_master(shared_browser_instance, data_dir, created_records,
                   "business_unit", "Business unit", "business_units.json", "businessUnits",
                   NavigationPage.business_units, BusinessUnits, "fill_business_unit")


@pytest.mark.regression
def test_create_location(shared_browser_instance, data_dir, created_records):
    _create_master(shared_browser_instance, data_dir, created_records,
                   "location", "Location", "location.json", "locations",
                   NavigationPage.location, Locations, "fill_location")


@pytest.mark.regression
def test_create_department(shared_browser_instance, data_dir, created_records):
    _create_master(shared_browser_instance, data_dir, created_records,
                   "department", "Department", "departments.json", "departments",
                   NavigationPage.departments, Departments, "fill_department")


@pytest.mark.regression
def test_create_sub_department(shared_browser_instance, data_dir, created_records):
    _create_master(shared_browser_instance, data_dir, created_records,
                   "sub_department", "Sub department", "sub_departments.json", "subDepartments",
                   NavigationPage.sub_departments, SubDepartments, "fill_sub_department")


@pytest.mark.smoke
@pytest.mark.regression
def test_create_designation(shared_browser_instance, data_dir, created_records):
    _create_master(shared_browser_instance, data_dir, created_records,
                   "designation", "Designation", "designation.json", "designation",
                   NavigationPage.designations, Designations, "fill_designation")


@pytest.mark.regression
def test_create_grade_band(shared_browser_instance, data_dir, created_records):
    _create_master(shared_browser_instance, data_dir, created_records,
                   "grade", "Grade", "grades_brands.json", "grades",
                   NavigationPage.grades_bands, Grades, "fill_grade")


@pytest.mark.regression
def test_create_cost_centre(shared_browser_instance, data_dir, created_records):
    _create_master(shared_browser_instance, data_dir, created_records,
                   "cost_center", "Cost centre", "costcentre.json", "cost_centers",
                   NavigationPage.cost_centers, CostCenters, "fill_cost_center")


@pytest.mark.regression
def test_create_employment_type(shared_browser_instance, data_dir, created_records):
    _create_master(shared_browser_instance, data_dir, created_records,
                   "employment_type", "Employment type", "employment_types.json", "employment_types",
                   NavigationPage.employment_types, EmploymentTypes, "fill_employment_type")


@pytest.mark.regression
def test_create_worker_category(shared_browser_instance, data_dir, created_records):
    _create_master(shared_browser_instance, data_dir, created_records,
                   "worker_category", "Worker category", "worker_categories.json", "worker_categories",
                   NavigationPage.worker_categories, WorkerCategories, "fill_worker_category")


@pytest.mark.regression
def test_create_work_location_type(shared_browser_instance, data_dir, created_records):
    _create_master(shared_browser_instance, data_dir, created_records,
                   "work_location_type", "Work location type", "work_location_type.json", "work_location_types",
                   NavigationPage.work_location_types, WorkLocationTypes, "fill_work_location_type")


# ----------------------------------------------------------------------
# Mapping tests: use the records created above (what to map is in mappings.json)
# ----------------------------------------------------------------------

@pytest.mark.regression
def test_map_from_department(shared_browser_instance, data_dir, created_records):
    # Department -> map the business unit, location and designation; assert each save toast
    _map_master(shared_browser_instance, data_dir, created_records, "department", NavigationPage.departments)


@pytest.mark.regression
def test_map_from_business_unit(shared_browser_instance, data_dir, created_records):
    # Business unit -> map the location; the department mapped above must be listed
    _map_master(shared_browser_instance, data_dir, created_records, "business_unit", NavigationPage.business_units)


@pytest.mark.regression
def test_check_mappings_in_location(shared_browser_instance, data_dir, created_records):
    # Location -> the mapped business unit and department must be listed
    _map_master(shared_browser_instance, data_dir, created_records, "location", NavigationPage.location)


@pytest.mark.regression
def test_map_from_designation(shared_browser_instance, data_dir, created_records):
    # Designation -> the mapped department must be listed; map the grade and assert the toast
    _map_master(shared_browser_instance, data_dir, created_records, "designation", NavigationPage.designations)


@pytest.mark.regression
def test_check_mappings_in_grade(shared_browser_instance, data_dir, created_records):
    # Grade -> the mapped designation must be listed
    _map_master(shared_browser_instance, data_dir, created_records, "grade", NavigationPage.grades_bands)


# ----------------------------------------------------------------------
# Deactivation tests: run after the mapping tests, in this order
# (department first: business unit, location and designation are still mapped to it)
# ----------------------------------------------------------------------

@pytest.mark.regression
def test_deactivate_department(shared_browser_instance, data_dir, created_records):
    # Dialog refuses (3 mappings) -> unmap business unit, location, designation -> deactivate
    _deactivate_master(shared_browser_instance, data_dir, created_records, "department", NavigationPage.departments)


@pytest.mark.regression
def test_deactivate_business_unit(shared_browser_instance, data_dir, created_records):
    # Dialog refuses (1 mapping: the location) -> unmap it, no department mapped -> deactivate
    _deactivate_master(shared_browser_instance, data_dir, created_records, "business_unit", NavigationPage.business_units)


@pytest.mark.regression
def test_deactivate_location(shared_browser_instance, data_dir, created_records):
    # Already unmapped from business unit and department: no validation, deactivates straight away
    _deactivate_master(shared_browser_instance, data_dir, created_records, "location", NavigationPage.location)


@pytest.mark.regression
def test_deactivate_designation(shared_browser_instance, data_dir, created_records):
    # Dialog refuses (1 mapping: the grade) -> unmap it, no department mapped -> deactivate
    _deactivate_master(shared_browser_instance, data_dir, created_records, "designation", NavigationPage.designations)


@pytest.mark.regression
def test_deactivate_grade(shared_browser_instance, data_dir, created_records):
    # Designation is already unmapped: no validation, deactivates straight away
    _deactivate_master(shared_browser_instance, data_dir, created_records, "grade", NavigationPage.grades_bands)


@pytest.mark.regression
def test_deactivate_sub_department(shared_browser_instance, data_dir, created_records):
    _deactivate_master(shared_browser_instance, data_dir, created_records, "sub_department", NavigationPage.sub_departments)


@pytest.mark.regression
def test_deactivate_cost_centre(shared_browser_instance, data_dir, created_records):
    _deactivate_master(shared_browser_instance, data_dir, created_records, "cost_center", NavigationPage.cost_centers)


@pytest.mark.regression
def test_deactivate_employment_type(shared_browser_instance, data_dir, created_records):
    _deactivate_master(shared_browser_instance, data_dir, created_records, "employment_type", NavigationPage.employment_types)


@pytest.mark.regression
def test_deactivate_worker_category(shared_browser_instance, data_dir, created_records):
    _deactivate_master(shared_browser_instance, data_dir, created_records, "worker_category", NavigationPage.worker_categories)


@pytest.mark.regression
def test_deactivate_work_location_type(shared_browser_instance, data_dir, created_records):
    _deactivate_master(shared_browser_instance, data_dir, created_records, "work_location_type", NavigationPage.work_location_types)