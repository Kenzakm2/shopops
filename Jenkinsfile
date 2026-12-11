pipeline {
  agent any

  options {
    timestamps()
    disableConcurrentBuilds()
    timeout(time: 40, unit: 'MINUTES')
  }

  parameters {
    choice(name: 'SERVICE', choices: ['catalog', 'ui', 'cart', 'orders', 'checkout'], description: 'Microservice a construire')
    booleanParam(name: 'FAIL_ON_CRITICAL', defaultValue: false, description: 'Echouer si Trivy trouve une faille CRITICAL')
  }

  environment {
    AWS_REGION = 'us-east-1'
    NAMESPACE  = 'retail'
    IMAGE_TAG  = "${env.BUILD_NUMBER}"
  }

  stages {
    stage('Checkout') {
      steps {
        checkout scm
        sh 'git log -1 --oneline'
      }
    }

    stage('Build image') {
      steps {
        sh 'docker build -t retail-${SERVICE}:${IMAGE_TAG} src/${SERVICE}'
      }
    }

    stage('Scan Trivy') {
      steps {
        sh 'trivy image --severity HIGH,CRITICAL --exit-code 0 --no-progress retail-${SERVICE}:${IMAGE_TAG}'
        script {
          if (params.FAIL_ON_CRITICAL) {
            sh 'trivy image --severity CRITICAL --exit-code 1 --no-progress retail-${SERVICE}:${IMAGE_TAG}'
          }
        }
      }
    }

    stage('Push ECR') {
      steps {
        sh '''
          ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
          REGISTRY=${ACCOUNT}.dkr.ecr.${AWS_REGION}.amazonaws.com
          aws ecr get-login-password --region ${AWS_REGION} | docker login --username AWS --password-stdin ${REGISTRY}
          docker tag retail-${SERVICE}:${IMAGE_TAG} ${REGISTRY}/retail-${SERVICE}:${IMAGE_TAG}
          docker push ${REGISTRY}/retail-${SERVICE}:${IMAGE_TAG}
        '''
      }
    }

    stage('Deploy EKS') {
      steps {
        withCredentials([file(credentialsId: 'kubeconfig-eks', variable: 'KUBECONFIG')]) {
          sh '''
            ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
            REGISTRY=${ACCOUNT}.dkr.ecr.${AWS_REGION}.amazonaws.com
            DEPLOY=${SERVICE}
            if [ "${SERVICE}" = "cart" ]; then DEPLOY=carts; fi
            kubectl set image deployment/${DEPLOY} "*=${REGISTRY}/retail-${SERVICE}:${IMAGE_TAG}" -n ${NAMESPACE}
            kubectl rollout status deployment/${DEPLOY} -n ${NAMESPACE} --timeout=300s
          '''
        }
      }
    }
  }

  post {
    always {
      sh 'docker rmi retail-${SERVICE}:${IMAGE_TAG} || true'
      sh 'docker image prune -f || true'
    }
  }
}
