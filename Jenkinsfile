pipeline {
  agent any
  options { timestamps(); disableConcurrentBuilds(); buildDiscarder(logRotator(numToKeepStr: '20')) }
  environment { IMAGE = "YOUR_REGISTRY/carebridge-hms:${BUILD_NUMBER}"; SONARQUBE = "SonarQube" }
  triggers { githubPush() }
  stages {
    stage('Checkout') { steps { checkout scm } }
    stage('Test') {
      steps {
        sh 'python3 -m venv .venv'
        sh '. .venv/bin/activate && pip install -r requirements-dev.txt'
        sh '. .venv/bin/activate && ruff check .'
        sh '. .venv/bin/activate && pytest --junitxml=test-results.xml --cov=app --cov-report=xml'
      }
      post { always { junit 'test-results.xml'; archiveArtifacts artifacts: 'coverage.xml', allowEmptyArchive: true } }
    }
    stage('SonarQube') {
      steps {
        withSonarQubeEnv("${SONARQUBE}") {
          sh 'sonar-scanner -Dsonar.projectKey=carebridge-hms -Dsonar.sources=app -Dsonar.tests=tests -Dsonar.python.coverage.reportPaths=coverage.xml'
        }
      }
    }
    stage('Quality Gate') { steps { timeout(time: 5, unit: 'MINUTES') { waitForQualityGate abortPipeline: true } } }
    stage('Build Image') { steps { sh 'docker build --pull -t "$IMAGE" .' } }
    stage('Image Scan') { steps { sh 'trivy image --exit-code 1 --severity HIGH,CRITICAL "$IMAGE"' } }
    stage('Push Image') {
      when { branch 'main' }
      steps {
        withCredentials([usernamePassword(credentialsId: 'registry-credentials', usernameVariable: 'REG_USER', passwordVariable: 'REG_PASS')]) {
          sh 'echo "$REG_PASS" | docker login YOUR_REGISTRY -u "$REG_USER" --password-stdin'
          sh 'docker push "$IMAGE"'
        }
      }
    }
    stage('GitOps Handoff') {
      when { branch 'main' }
      steps { echo 'Update the protected GitOps repository with immutable image tag; Argo CD reconciles after review/merge.' }
    }
  }
  post { always { sh 'docker logout YOUR_REGISTRY || true' } }
}
