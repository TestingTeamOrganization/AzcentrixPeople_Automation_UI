import json

import pytest

from pageobject.login import LoginPage
from pageobject.navigation.navigation_page import NavigationPage
from pageobject.organization_masters.business_unit_page import BusinessUnits
from pageobject.organization_masters.cost_centre_page import CostCenters
from pageobject.organization_masters.departments_page import Departments
from pageobject.organization_masters.designation_page import Designations
from pageobject.organization_masters.employment_type import EmploymentTypes
from pageobject.organization_masters.grades_bands_page import Grades
from pageobject.organization_masters.locations_page import Locations
from pageobject.organization_masters.sub_departments_page import SubDepartments
from pageobject.organization_masters.work_categories_page import WorkerCategories
from pageobject.organization_masters.work_location_type_page import WorkLocationTypes


# ----------------------------------------------------------------------
# Helpers shared by every organization master test
# ----------------------------------------------------------------------

def _load_first(data_dir, file_name, list_key):
    """Read data/organization_master_data/<file_name> and return the first entry under list_key."""
    path = data_dir / "organization_master_data" / file_name
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)[list_key][0]


def _login_and_navigate(browserInstance, admin_one):
    """Log in with admin_one and return the navigation helper."""
    LoginPage(browserInstance).signIn(
        admin_one.credentials.company_code,
        admin_one.credentials.username,
        admin_one.credentials.password,
    )
    return NavigationPage(browserInstance)


def _check_saved(entered_code, entered_name, code_prefix, expected_name, label):
    """Check the code returned by the page starts with the JSON prefix and the name matches the JSON."""
    assert entered_code, f"{label} code was not returned"

    assert entered_code.startswith(code_prefix), \
        f"Generated {label} code does not match expected prefix"

    assert entered_name == expected_name, \
        f"Returned {label} name does not match the JSON"

    print(f"{label} created and verified successfully: {entered_code} / {entered_name}")


# ----------------------------------------------------------------------
# One test per organization master screen
# ----------------------------------------------------------------------

@pytest.mark.smoke
@pytest.mark.regression
def test_create_business_unit(browserInstance, admin_one, data_dir):
    data = _load_first(data_dir, "business_units.json", "businessUnits")
    navi = _login_and_navigate(browserInstance, admin_one)

    navi.business_units()
    # fill_business_unit() opens the form itself, fills and saves it, then searches the saved record
    code, name = BusinessUnits(browserInstance).fill_business_unit(data)

    _check_saved(code, name,
                 data["basic_information"]["business_unit_code"],
                 data["basic_information"]["business_unit_name"],
                 "Business unit")


@pytest.mark.regression
def test_create_location(browserInstance, admin_one, data_dir):
    data = _load_first(data_dir, "location.json", "locations")
    navi = _login_and_navigate(browserInstance, admin_one)

    navi.location()
    code, name = Locations(browserInstance).fill_location(data)

    _check_saved(code, name,
                 data["basic_information"]["location_code"],
                 data["basic_information"]["location_name"],
                 "Location")


@pytest.mark.regression
def test_create_department(browserInstance, admin_one, data_dir):
    data = _load_first(data_dir, "departments.json", "departments")
    navi = _login_and_navigate(browserInstance, admin_one)

    navi.departments()
    code, name = Departments(browserInstance).fill_department(data)

    _check_saved(code, name,
                 data["basic_information"]["department_code"],
                 data["basic_information"]["department_name"],
                 "Department")


@pytest.mark.regression
def test_create_sub_department(browserInstance, admin_one, data_dir):
    data = _load_first(data_dir, "sub_departments.json", "subDepartments")
    navi = _login_and_navigate(browserInstance, admin_one)

    navi.sub_departments()
    code, name = SubDepartments(browserInstance).fill_sub_department(data)

    _check_saved(code, name,
                 data["basic_information"]["sub_department_code"],
                 data["basic_information"]["sub_department_name"],
                 "Sub department")


@pytest.mark.smoke
@pytest.mark.regression
def test_create_designation(browserInstance, admin_one, data_dir):
    data = _load_first(data_dir, "designation.json", "designation")
    navi = _login_and_navigate(browserInstance, admin_one)

    navi.designations()
    code, name = Designations(browserInstance).fill_designation(data)

    _check_saved(code, name,
                 data["basic_information"]["designation_code"],
                 data["basic_information"]["designation_name"],
                 "Designation")


@pytest.mark.regression
def test_create_grade_band(browserInstance, admin_one, data_dir):
    data = _load_first(data_dir, "grades_brands.json", "grades")
    navi = _login_and_navigate(browserInstance, admin_one)

    navi.grades_bands()
    code, name = Grades(browserInstance).fill_grade(data)

    _check_saved(code, name,
                 data["basic_information"]["grade_code"],
                 data["basic_information"]["grade_name"],
                 "Grade")


@pytest.mark.regression
def test_create_cost_centre(browserInstance, admin_one, data_dir):
    data = _load_first(data_dir, "costcentre.json", "cost_centers")
    navi = _login_and_navigate(browserInstance, admin_one)

    navi.cost_centers()
    code, name = CostCenters(browserInstance).fill_cost_center(data)

    _check_saved(code, name,
                 data["basic_information"]["cost_center_code"],
                 data["basic_information"]["cost_center_name"],
                 "Cost centre")


@pytest.mark.regression
def test_create_employment_type(browserInstance, admin_one, data_dir):
    data = _load_first(data_dir, "employment_types.json", "employment_types")
    navi = _login_and_navigate(browserInstance, admin_one)

    navi.employment_types()
    code, name = EmploymentTypes(browserInstance).fill_employment_type(data)

    _check_saved(code, name,
                 data["basic_information"]["employment_type_code"],
                 data["basic_information"]["employment_type_name"],
                 "Employment type")


@pytest.mark.regression
def test_create_worker_category(browserInstance, admin_one, data_dir):
    data = _load_first(data_dir, "worker_categories.json", "worker_categories")
    navi = _login_and_navigate(browserInstance, admin_one)

    navi.worker_categories()
    code, name = WorkerCategories(browserInstance).fill_worker_category(data)

    _check_saved(code, name,
                 data["basic_information"]["worker_category_code"],
                 data["basic_information"]["worker_category_name"],
                 "Worker category")


@pytest.mark.regression
def test_create_work_location_type(browserInstance, admin_one, data_dir):
    data = _load_first(data_dir, "work_location_type.json", "work_location_types")
    navi = _login_and_navigate(browserInstance, admin_one)

    navi.work_location_types()
    code, name = WorkLocationTypes(browserInstance).fill_work_location_type(data)

    _check_saved(code, name,
                 data["basic_information"]["work_location_type_code"],
                 data["basic_information"]["work_location_type_name"],
                 "Work location type")
