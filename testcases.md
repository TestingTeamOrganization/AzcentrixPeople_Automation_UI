# Test Cases

Manual-readable test case list for the UI automation suite in `tests/`. Each entry maps to one pytest test function. Steps and expected results are taken from the test code, the page objects it calls, and the JSON data in `data/`.

Run commands: `python -m pytest <file>` (see `pytest.ini` for markers: `smoke`, `regression`, `parallel`).

---

## 1. Login — `tests/login/test_login.py`

| ID | Test function | Markers | Preconditions | Steps | Expected result |
|----|---------------|---------|---------------|-------|-----------------|
| LOGIN-01 | `test_logins` | smoke, regression, parallel | Login page open; `.env` has admin one credentials for the selected environment | 1. Enter company code, login ID and password of admin one.<br>2. Click **Sign In**.<br>3. Open the account menu and click **Sign out**. | Sign-in succeeds; sign-out succeeds and the **Sign In** button is visible again. |
| LOGIN-02 | `test_valid_message_displayed` | parallel | Login page open, fields empty | 1. Click **Sign In** without entering anything. | Field errors are shown: "Enter your company code.", "Enter your Login ID.", "Enter your password.". |
| LOGIN-03 | `test_forgot_password` | regression | Login page open; admin one credentials available | 1. Click **Forgot password?**.<br>2. Heading "Reset your password" is shown.<br>3. Enter company code and login ID.<br>4. Click **Send reset instructions**. | Status message "Password reset instructions have been sent" is shown. The **Back to company login** link returns to the login page. |

---

## 2. Company profile — `tests/organisation/test_company_profile.py`

| ID | Test function | Markers | Preconditions | Steps | Expected result |
|----|---------------|---------|---------------|-------|-----------------|
| CP-01 | `test_save_company_profile` | smoke, regression | Test data in `data/Company_profile.json` (`company_profile[0]`) | 1. Sign in as admin one.<br>2. Go to Organization > Company Setup > Company Profile.<br>3. Confirm the page loaded and the Company code field is disabled.<br>4. Click **Edit** on Basic information and fill every section from the JSON.<br>5. Click **Save profile**.<br>6. Reload the page and compare every field with the JSON. | Toast "Company profile saved." is shown. The status badge shows **Complete**. After reload, every saved value matches the JSON. |

---

## 3. Legal entity — `tests/organisation/test_Legal_Entities.py`

| ID | Test function | Markers | Preconditions | Steps | Expected result |
|----|---------------|---------|---------------|-------|-----------------|
| LE-01 | `test_create_legal_entity` | smoke, regression | Test data in `data/Legal_entities.json` (`legal_entities[0]`) | 1. Sign in as admin one.<br>2. Go to Legal Entities.<br>3. Fill and submit the form (the form is opened by the page object).<br>4. Read back the entered entity code.<br>5. Open the created entity and verify it. | Entered code is returned and starts with the JSON `entity_code` prefix (a timestamp is appended). The verify step finds every field equal to the submitted value. |

---

## 4. Positions — `tests/organization_structure/test_positions.py`

Parametrized: one run per entry in `data/organization_structure_data/positions.json`. All four runs sign in, open Organization Structure > Positions, open **Add position**, enter the data, click submit, and check the required-field alerts. The entries have no `create` flag, so the position is **not saved** in these runs.

| ID | Test id (parameter) | Markers | Input | Expected result |
|----|---------------------|---------|-------|-----------------|
| POS-01 | `test_create_positions[both_required]` | smoke, regression | Position code and name left blank | Alerts "Position code is required." and "Position name is required." are both visible after submit. |
| POS-02 | `test_create_positions[code_required]` | smoke, regression | Code blank, name "QA Engineer 2" | Only "Position code is required." is visible. The name alert is hidden. The name field keeps its value. |
| POS-03 | `test_create_positions[name_required]` | smoke, regression | Code "POS-QA-03", name blank | Only "Position name is required." is visible. The code alert is hidden. The code field keeps its value. |
| POS-04 | `test_create_positions[both_filled]` | smoke, regression | Code "POS-QA-04", name "QA Engineer 4" | No required-field alert is visible. Both values stay in the fields. |

---

## 5. Organization masters — `tests/organisation/test_Organisation_Master.py`

This file is order-dependent. It must run in one go, not split across xdist workers. Run order:

1. **Create** tests (CRUD-C) store each record's code and name in a shared `created_records` dictionary.
2. **Mapping** tests (MAP) use those records. They skip if a required record was not created in the run.
3. **Deactivation** tests (DEA) run last, in the order listed. A department is deactivated first, because its business unit, location and designation are still mapped to it.

Every test runs on the shared, already signed-in browser page. A panel left open by a failed test is closed by an autouse fixture before the next test.

### 5.1 Create and verify (CRUD-C)

Common steps for every master: load the first entry from its JSON file in `data/organization_master_data/`, open the screen from the navigation menu, check empty-form validation, fill and submit the form, then verify.

Common expected results: the form shows validation on an empty submit; the save toast, closed form and new row in the list are checked by the page object; the returned code is not empty; if `manual_code` is not false, the returned code starts with the JSON `<key>_code` prefix; the returned name equals the JSON `<key>_name`; the record is stored for the mapping and deactivation tests.

| ID | Test function | Markers | JSON data file | Master |
|----|---------------|---------|----------------|--------|
| CRUD-01 | `test_create_business_unit` | smoke, regression | `business_units.json` | Business unit |
| CRUD-02 | `test_create_location` | regression | `location.json` | Location |
| CRUD-03 | `test_create_department` | regression | `departments.json` | Department |
| CRUD-04 | `test_create_sub_department` | regression | `sub_departments.json` | Sub department |
| CRUD-05 | `test_create_designation` | smoke, regression | `designation.json` | Designation |
| CRUD-06 | `test_create_grade_band` | regression | `grades_brands.json` | Grade |
| CRUD-07 | `test_create_cost_centre` | regression | `costcentre.json` | Cost centre |
| CRUD-08 | `test_create_employment_type` | regression | `employment_types.json` | Employment type |
| CRUD-09 | `test_create_worker_category` | regression | `worker_categories.json` | Worker category |
| CRUD-10 | `test_create_work_location_type` | regression | `work_location_type.json` | Work location type |

### 5.2 Mapping (MAP)

Mappings come from `data/organization_master_data/mappings.json`. For each editable section, the test ticks the record, saves, and checks the toast. For each read-only section, it checks that the mapped record is listed. If a required record was not created in this run, the test is skipped.

| ID | Test function | Markers | Steps | Expected result |
|----|---------------|---------|-------|-----------------|
| MAP-01 | `test_map_from_department` | regression | Open Department > Mappings. Map Business unit, Location and Designation. | Toasts "Business units saved.", "Locations saved." and "Designations saved." are shown in turn. Before mapping Business units, the page shows no match for the past effective-from date (checked by `assert_no_match_for_past_effective_from`). |
| MAP-02 | `test_map_from_business_unit` | regression | Open Business unit > Mappings. Map Location. Check Departments. | Toast "Locations saved." is shown. The department from MAP-01 is listed under Departments. |
| MAP-03 | `test_check_mappings_in_location` | regression | Open Location > Mappings. Check Business units and Departments (read-only). | The business unit and department from earlier tests are listed. |
| MAP-04 | `test_map_from_designation` | regression | Open Designation > Mappings. Map Allowed grades. Check Departments. | Toast "Allowed grades saved." is shown. The department from MAP-01 is listed under Departments. |
| MAP-05 | `test_check_mappings_in_grade` | regression | Open Grade > Mappings. Check Designations (read-only). | The designation from earlier tests is listed. |

### 5.3 Deactivation (DEA)

Deactivation data comes from `data/organization_master_data/deactivation.json` (reason: "Automation test deactivation"). Every master starts **Active** and must end **Inactive**.

- If the master has mappings: the deactivation dialog first refuses and shows the mapped count. The test cancels, unmaps each section in `mappings.json`, checks that the read-only sections listed in `expect_empty` are empty, then deactivates.
- If the master has no mappings: the dialog opens and deactivation goes through directly.

| ID | Test function | Markers | Mapped count in dialog | Expected result |
|----|---------------|---------|------------------------|-----------------|
| DEA-01 | `test_deactivate_department` | regression | 3 (business unit, location, designation) | Before: status Active. Dialog shows the record id and refuses with 3 mappings. After unmapping all three sections, the dialog allows deactivation with the reason. Final status: Inactive. |
| DEA-02 | `test_deactivate_business_unit` | regression | 1 (location) | Dialog refuses with 1 mapping. After unmapping Locations, Departments is empty. Final status: Inactive. |
| DEA-03 | `test_deactivate_location` | regression | 0 | Deactivates straight away. Final status: Inactive. |
| DEA-04 | `test_deactivate_designation` | regression | 1 (grade) | Dialog refuses with 1 mapping. After unmapping Allowed grades, Departments is empty. Final status: Inactive. |
| DEA-05 | `test_deactivate_grade` | regression | 0 | Deactivates straight away. Final status: Inactive. |
| DEA-06 | `test_deactivate_sub_department` | regression | 0 | Deactivates straight away. Final status: Inactive. |
| DEA-07 | `test_deactivate_cost_centre` | regression | 0 | Deactivates straight away. Final status: Inactive. |
| DEA-08 | `test_deactivate_employment_type` | regression | 0 | Deactivates straight away. Final status: Inactive. |
| DEA-09 | `test_deactivate_worker_category` | regression | 0 | Deactivates straight away. Final status: Inactive. |
| DEA-10 | `test_deactivate_work_location_type` | regression | 0 | Deactivates straight away. Final status: Inactive. |

Note: DEA-02 to DEA-10 use the records created in CRUD-01 to CRUD-10. If a create test fails, the matching later tests are skipped, not failed.

---

## Notes and gaps

- **Test data:** all tests read from `data/`. Credentials come from `.env` (`<ENV>_ADMIN_ONE_*`). `data/Login-Credential.json` is not used.
- **Environment:** choose with `--env dev|testing`. Browser with `--browser_name chrome|edge|firefox|webkit`.
- **Unused fixture:** `test_valid_message_displayed` takes a `playwright` argument it does not use.
- **Positions:** the position is never saved in the current data, because no entry sets `create: true`. Saving is not covered by a test.
- **Organization masters:** the mapping and deactivation checks assume the create tests ran first in the same module run.
