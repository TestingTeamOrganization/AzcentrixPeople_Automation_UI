// =====================================================================
//  Azcentrix People UI Automation - Jenkins pipeline (Linux agent + Docker)
//
//  Tests run inside the official Playwright image, so the agent only needs
//  Docker (the jenkins user must be in the docker group). Python, browsers,
//  Google Chrome, Microsoft Edge and xvfb all come from the image.
//
//  Jenkins needs:
//    - Credentials: github-ssh-key        SSH Username with private key
//                   azcentrix-env-file    Secret file (.env)
//    - Plugins:     Allure Jenkins Plugin, JUnit
//    - Tool:        Manage Jenkins -> Tools -> Allure Commandline,
//                   name "allure", "Install automatically"
// =====================================================================

pipeline {

    agent any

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

    environment {
        GIT_URL        = 'git@github.com:TestingTeamOrganization/AzcentrixPeople_Automation_UI.git'
        GIT_CREDS_ID   = 'github-ssh-key'
        ENV_FILE_CREDS = 'azcentrix-env-file'
        TEST_IMAGE     = 'azcentrix-ui-tests:pw-1.65.0'
    }

    options {
        timestamps()
        skipDefaultCheckout()
        timeout(time: 90, unit: 'MINUTES')
        buildDiscarder(logRotator(numToKeepStr: '20'))
        disableConcurrentBuilds()
    }

    triggers {
        pollSCM('H/5 * * * *')
    }

    stages {

        stage('1. Checkout from GitHub') {
            steps {
                git branch: "${params.BRANCH}",
                    url: "${GIT_URL}",
                    credentialsId: "${GIT_CREDS_ID}"
            }
        }

        stage('2. Build test image') {
            steps {
                // Docker caches this image: only the first build (or a change in
                // requirements.txt) downloads and installs; later builds take seconds.
                writeFile file: '.ci/Dockerfile', text: '''FROM mcr.microsoft.com/playwright/python:v1.65.0-noble
ENV PIP_BREAK_SYSTEM_PACKAGES=1
COPY requirements.txt /tmp/requirements.txt
RUN python3 -m pip install --no-cache-dir -r /tmp/requirements.txt allure-pytest==2.16.2
RUN python3 -m playwright install chrome msedge
'''
                sh '''
                    cp requirements.txt .ci/requirements.txt
                    docker build -t "$TEST_IMAGE" .ci
                '''
            }
        }

        stage('3. Load .env credentials') {
            steps {
                withCredentials([file(credentialsId: "${ENV_FILE_CREDS}", variable: 'SECRET_ENV')]) {
                    sh 'cp "$SECRET_ENV" .env && chmod 600 .env'
                }
            }
        }

        stage('4. Run tests') {
            steps {
                script {
                    def markerArg   = (params.MARKER == 'all') ? '' : "-m ${params.MARKER}"
                    def parallelArg = (params.PARALLEL == 'auto') ? '-n auto' : ''

                    sh 'rm -rf reports allure-results && mkdir -p reports allure-results'

                    // Shown in the Environment panel of the Allure report
                    writeFile file: 'allure-results/environment.properties', text: """Environment=${params.ENVIRONMENT}
Browser=${params.BROWSER}
Marker=${params.MARKER}
Branch=${params.BRANCH}
Jenkins.Build=${env.BUILD_NUMBER}
"""

                    sh """
                        docker run --rm --init --ipc=host \
                            -u "\$(id -u):\$(id -g)" -e HOME=/tmp \
                            -v "\$WORKSPACE":/work -w /work \
                            "\$TEST_IMAGE" \
                            xvfb-run -a python3 -m pytest tests ${markerArg} ${parallelArg} \
                                --env=${params.ENVIRONMENT} --browser_name=${params.BROWSER} \
                                --junitxml=reports/junit.xml --alluredir=allure-results
                    """
                }
            }
        }
    }

    post {
        always {
            junit testResults: 'reports/junit.xml', allowEmptyResults: true

            // Allure report: "Allure Report" link and trend graph on the job and build pages
            allure includeProperties: false, results: [[path: 'allure-results']]

            // pytest-html report as a downloadable file
            archiveArtifacts artifacts: 'reports/**', allowEmptyArchive: true

            sh 'rm -f .env'
        }
        success {
            echo "PASSED - ${params.MARKER} tests on ${params.ENVIRONMENT} / ${params.BROWSER}"
        }
        failure {
            echo "FAILED - ${params.MARKER} tests on ${params.ENVIRONMENT} / ${params.BROWSER}. Open the Allure Report on the build page."
        }
    }
}
