// CodeHuddle CI/CD pipeline
// Every push to GitHub -> install -> lint -> unit tests -> (main only) deploy
// -> announce in Webex who deployed which feature.
//
// Jenkins credentials required (Manage Jenkins > Credentials, kind "Secret text"):
//   webex-bot-token   Webex bot access token
//   webex-room-id     ID of the team's Webex space

pipeline {
    agent any

    options {
        timestamps()
        disableConcurrentBuilds()
        buildDiscarder(logRotator(numToKeepStr: '20'))
    }

    triggers {
        githubPush()               // GitHub webhook -> instant build (needs a public URL, e.g. ngrok)
        pollSCM('H/2 * * * *')     // fallback: check GitHub every ~2 minutes
    }

    environment {
        GITHUB_REPO = 'mikshujeong/social-coding-app'   // used to link PRs and look up GitHub logins
        PYTHONUNBUFFERED = '1'
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
                sh 'git log -1 --pretty="Commit %h by %an: %s"'
            }
        }

        stage('Install dependencies') {
            steps {
                sh '''
                    python3 -m venv .venv
                    . .venv/bin/activate
                    pip install --quiet --upgrade pip
                    pip install --quiet -r requirements.txt
                '''
            }
        }

        stage('Lint (flake8)') {
            steps {
                sh '. .venv/bin/activate && flake8 app notifier tests'
            }
        }

        stage('Unit tests') {
            steps {
                sh '''
                    . .venv/bin/activate
                    mkdir -p reports
                    python -m pytest --junitxml=reports/junit.xml
                '''
            }
            post {
                always {
                    junit allowEmptyResults: true, testResults: 'reports/junit.xml'
                }
            }
        }

        stage('Smoke test') {
            steps {
                sh '''
                    . .venv/bin/activate
                    python -m app.main --version
                    python -m app.main features
                '''
            }
        }

        stage('Deploy to main') {
            when { expression { isMainBranch() } }
            steps {
                sh '''
                    mkdir -p dist
                    tar czf dist/codehuddle-build-${BUILD_NUMBER}.tar.gz app notifier requirements.txt team.json README.md
                '''
                archiveArtifacts artifacts: 'dist/*.tar.gz', fingerprint: true
            }
        }
    }

    post {
        success  { notifyWebex('success') }
        unstable { notifyWebex('unstable') }
        failure  { notifyWebex('failure') }
    }
}

def isMainBranch() {
    def branch = env.BRANCH_NAME ?: env.GIT_BRANCH ?: ''
    return branch == 'main' || branch.endsWith('/main')
}

def notifyWebex(String status) {
    withCredentials([
        string(credentialsId: 'webex-bot-token', variable: 'WEBEX_BOT_TOKEN'),
        string(credentialsId: 'webex-room-id', variable: 'WEBEX_ROOM_ID')
    ]) {
        // The notifier uses only the Python standard library, so it runs even if `pip install` failed.
        sh "python3 -m notifier.webex_notify --status ${status} --junit reports/junit.xml || true"
    }
}
