pipeline {
  agent any

  options {
    timestamps()
    disableConcurrentBuilds()
    timeout(time: 45, unit: 'MINUTES')
  }

  triggers { githubPush() }

  parameters {
    choice(name: 'SERVICE', choices: ['auto', 'catalog', 'ui', 'cart', 'orders', 'checkout'], description: 'auto = service modifie dans le dernier commit')
    booleanParam(name: 'FAIL_ON_CRITICAL', defaultValue: false, description: 'Echouer si Trivy trouve une faille CRITICAL')
  }

  environment {
    AWS_REGION      = 'us-east-1'
    IMAGE_TAG       = "${env.BUILD_NUMBER}"
    TMPDIR          = '/var/lib/jenkins/tmp'
    TRIVY_CACHE_DIR = '/var/lib/jenkins/trivy-cache'
  }

  stages {
    stage('Checkout') {
      steps {
        checkout scm
        script {
          def svc = params.SERVICE ?: 'auto'
          if (svc == 'auto') {
            svc = sh(returnStdout: true, script: "git diff --name-only HEAD~1 HEAD | grep '^src/' | cut -d/ -f2 | sort -u | head -1 || true").trim()
          }
          def valid = ['ui', 'catalog', 'cart', 'orders', 'checkout']
          if (valid.contains(svc)) {
            env.SERVICE_NAME = svc
            env.DEPLOY_NAME  = (svc == 'cart') ? 'carts' : svc
            env.RUN_BUILD    = 'true'
          } else {
            env.RUN_BUILD = 'false'
            echo 'Aucun microservice modifie : rien a construire.'
          }
        }
      }
    }

    stage('Build image') {
      when { expression { env.RUN_BUILD == 'true' } }
      steps {
        sh 'docker build -t retail-${SERVICE_NAME}:${IMAGE_TAG} src/${SERVICE_NAME}'
      }
    }

    stage('Scan Trivy') {
      when { expression { env.RUN_BUILD == 'true' } }
      steps {
        sh 'trivy image --severity HIGH,CRITICAL --exit-code 0 --no-progress retail-${SERVICE_NAME}:${IMAGE_TAG}'
        script {
          if (params.FAIL_ON_CRITICAL) {
            sh 'trivy image --severity CRITICAL --exit-code 1 --no-progress retail-${SERVICE_NAME}:${IMAGE_TAG}'
          }
        }
      }
    }

    stage('Push ECR') {
      when { expression { env.RUN_BUILD == 'true' } }
      steps {
        sh '''
          ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
          REGISTRY=${ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com
          aws ecr get-login-password --region ${AWS_REGION} | docker login --username AWS --password-stdin ${REGISTRY}
          docker tag retail-${SERVICE_NAME}:${IMAGE_TAG} ${REGISTRY}/retail-${SERVICE_NAME}:${IMAGE_TAG}
          docker tag retail-${SERVICE_NAME}:${IMAGE_TAG} ${REGISTRY}/retail-${SERVICE_NAME}:latest
          docker push ${REGISTRY}/retail-${SERVICE_NAME}:${IMAGE_TAG}
          docker push ${REGISTRY}/retail-${SERVICE_NAME}:latest
        '''
      }
    }

    stage('Deploy EKS') {
      when { expression { env.RUN_BUILD == 'true' } }
      steps {
        withCredentials([file(credentialsId: 'kubeconfig-eks', variable: 'KUBECONFIG')]) {
          sh '''
            ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
            REGISTRY=${ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com
            kubectl set image deployment/${DEPLOY_NAME} "*=${REGISTRY}/retail-${SERVICE_NAME}:${IMAGE_TAG}" -n retail
            kubectl rollout status deployment/${DEPLOY_NAME} -n retail --timeout=300s
            kubectl get pods -n retail
          '''
        }
      }
    }
  }

  post {
    always {
      sh 'docker image prune -af --filter "until=24h" || true'
    }
  }
}