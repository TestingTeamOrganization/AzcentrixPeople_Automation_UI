class NavigationPage:

    def __init__(self, page):
        self.page =page

    def orgainsation(self):
        organization_menu =self.page.get_by_role("link",name="Organization", exact=True)
        organization_menu.click()

    def companysetup(self):
        self.orgainsation()
        company_setup =self.page.get_by_role("link",name='Company Setup', exact=True)
        company_setup.click()

    def legalentities(self):
        self.orgainsation()
        self.companysetup()
        legal_entities =self.page.get_by_role("link",name='Legal Entities', exact=True)
        legal_entities.click()

    def companyprofile(self):
        self.orgainsation()
        self.companysetup()
        company_profile = self.page.get_by_role("link", name="Company Profile", exact=True)
        company_profile.click()



    def organizationMaster(self):
        self.page.get_by_role("link",name="Organization Masters",exact=True).click()

    def business_units(self):
        self.orgainsation()
        self.organizationMaster()
        self.page.get_by_role("link",name="Business Units",exact=True).click()

    def location(self):
        self.orgainsation()
        self.organizationMaster()
        self.page.get_by_role("link",name="Locations",exact=True).click()

    def departments(self):
        self.orgainsation()
        self.organizationMaster()
        self.page.get_by_role("link",name="Departments",exact=True).click()

    def sub_departments(self):
        self.orgainsation()
        self.organizationMaster()
        self.page.get_by_role("link",name="Sub Departments",exact=True).click()

    def designations(self):
        self.orgainsation()
        self.organizationMaster()
        self.page.get_by_role("link",name="Designations",exact=True).click()

    def grades_bands(self):
        self.orgainsation()
        self.organizationMaster()
        self.page.get_by_role("link",name="Grades / Bands",exact=True).click()

    def cost_centers(self):
        self.orgainsation()
        self.organizationMaster()
        self.page.get_by_role("link",name="Cost Centers",exact=True).click()

    def employment_types(self):
        self.orgainsation()
        self.organizationMaster()
        self.page.get_by_role("link",name="Employment Types",exact=True).click()

    def worker_categories(self):
        self.orgainsation()
        self.organizationMaster()
        self.page.get_by_role("link",name="Worker Categories",exact=True).click()

    def work_location_types(self):
        self.orgainsation()
        self.organizationMaster()
        self.page.get_by_role("link",name="Work Location Types",exact=True).click()

    def organizationStructure(self):
        self.page.get_by_role("link", name="Organization Structure", exact=True).click()

    def positions(self):
        self.orgainsation()
        self.organizationStructure()
        self.page.get_by_role("link", name="Positions", exact=True).click()