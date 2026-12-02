    // =====================================================================
//  Azcentrix People UI Automation - Jenkins pipeline (Windows agent)
//
//  Run it: Jenkins job -> "Build with Parameters" -> pick the choices.
//  Credentials used (create once in Jenkins, see docs/JENKINS_SETUP.md):
//    - github-ssh-key        SSH Username with private key   (clone from GitHub)
//    - azcentrix-env-file    Secret file (.env)              (test logins and URLs)
// =====================================================================

pipeline {

   // agent { label 'windows' }     // label of the Jenkins Windows agent that has Python 3.12 installed
    agent any

    // ---------- CHOICE PARAMETERS (what DevOps picks at build time) ----------
    parameters {
        choice(name: 'ENVIRONMENT', choices: ['testing', 'dev'],
               description: 'Server to test against (testing = default)')

        choice(name: 'MARKER', choices: ['smoke', 'regression', 'all'],
               description: 'Test tag to run: smoke = quick checks, regression = full suite, all = everything')

        choice(name: 'BROWSER', choices: ['chrome', 'edge', 'firefox', 'webkit'],
               description: 'Browser to run the tests in')

        choice(name: 'PARALLEL', choices: ['no', 'auto'],
               description: 'no = one test at a time (safe default). auto = run in parallel (pytest-xdist)')

        string(name: 'BRANCH', defaultValue: 'main',
               description: 'Git branch to test')
    }

    // ---------- FIXED SETTINGS (change only if the repo or server moves) ----------
    environment {
        GIT_URL        = 'git@github.com:TestingTeamOrganization/AzcentrixPeople_Automation_UI.git'
        GIT_CREDS_ID   = 'github-ssh-key'
        ENV_FILE_CREDS = 'azcentrix-env-file'
        PYTHON_VERSION = '3.12'
    }

    options {
        timestamps()
        skipDefaultCheckout()
        timeout(time: 90, unit: 'MINUTES')
        buildDiscarder(logRotator(numToKeepStr: '20'))
        disableConcurrentBuilds()   // two runs at once would share the test logins
    }

    // Poll GitHub every 5 minutes; a build starts when new code is pushed.
    // (Optional, faster: install the GitHub plugin and use a webhook instead.)
    triggers {
        pollSCM('H/5 * * * *')
    }

    stages {

        // ---------------------------------------------------------------
        stage('1. Checkout from GitHub') {
            steps {
                git branch: "${params.BRANCH}",
                    url: "${GIT_URL}",
                    credentialsId: "${GIT_CREDS_ID}"
            }
        }

        // ---------------------------------------------------------------
        stage('2. Load .env credentials') {
            steps {
                // Copies the .env secret file stored in Jenkins into the workspace.
                // The file is never printed to the log.
                withCredentials([file(credentialsId: "${ENV_FILE_CREDS}", variable: 'SECRET_ENV')]) {
                    bat 'copy /Y "%SECRET_ENV%" ".env"'
                }
            }
        }

        // ---------------------------------------------------------------
        stage('3. Install Python, Playwright and browsers') {
            steps {
                bat '''
                    if not exist .venv py -%PYTHON_VERSION% -m venv .venv
                    call .venv\\Scripts\\activate.bat
                    python -m pip install --upgrade pip
                    pip install -r requirements.txt
                    python -m playwright install chromium firefox webkit
                '''
            }
        }

        // ---------------------------------------------------------------
        stage('4. Run tests') {
            steps {
                script {
                    // "all" means no marker filter, so no -m argument is added
                    def markerArg    = (params.MARKER == 'all') ? '' : "-m ${params.MARKER}"
                    def parallelArg  = (params.PARALLEL == 'auto') ? '-n auto' : ''

                    // Test results go to reports\ (HTML) and reports\junit.xml (for Jenkins trend graphs)
                    bat """
                        call .venv\\Scripts\\activate.bat
                        python -m pytest tests ${markerArg} ${parallelArg} --env=${params.ENVIRONMENT} --browser_name=${params.BROWSER} --junitxml=reports\\junit.xml
                    """
                }
            }
        }
    }

    // ---------- REPORTS AND CLEANUP (always run, even if tests fail) ----------
    post {
        always {
            // Test results table and pass/fail trend in the Jenkins job page
            junit testResults: 'reports/junit.xml', allowEmptyResults: true

            // Downloadable HTML report (self-contained, opens in any browser)
            archiveArtifacts artifacts: 'reports/**', allowEmptyArchive: true

            // Never leave the secret .env file on the agent
            bat 'if exist .env del /F /Q .env'
        }
        success {
            echo "PASSED - ${params.MARKER} tests on ${params.ENVIRONMENT} / ${params.BROWSER}"
        }
        failure {
            echo "FAILED - ${params.MARKER} tests on ${params.ENVIRONMENT} / ${params.BROWSER}. Open the HTML report in Build Artifacts."
        }
    }
}
