// =====================================================================
//  MiniStore - CI/CD pipeline (CSC336 Lab Project)
//  GitHub -> Build -> Unit Tests -> Docker Images -> Selenium Tests
//         -> Kubernetes (Minikube) -> Prometheus/Grafana -> Cleanup
// =====================================================================
pipeline {
    agent any

    parameters {
        string(name: 'CLEANUP_DELAY_MINUTES', defaultValue: '30',
               description: 'Minutes to wait before cleanup (time to verify app + monitoring)')
        booleanParam(name: 'DEMO_SELENIUM_FAILURE', defaultValue: false,
                     description: 'Tick to run a deliberately failing Selenium test (failure screenshot demo)')
    }

    environment {
        DOCKERHUB_USER = 'daniyalnaseer'        // DockerHub username
        IMAGE_TAG      = "v${BUILD_NUMBER}"
        APP_NS         = 'ministore'
        MON_NS         = 'monitoring'
        SERVICES       = 'user-service product-service frontend'
    }

    triggers {
        githubPush()                             // GitHub webhook trigger
    }

    options {
        timestamps()
        skipDefaultCheckout(true)
        disableConcurrentBuilds()
        buildDiscarder(logRotator(numToKeepStr: '15'))
    }

    stages {

        // ------------------------------------------------------------- 1
        stage('Code Fetch') {
            steps {
                script {
                    def scmVars = checkout scm
                    env.GIT_BRANCH = scmVars.GIT_BRANCH
                    env.GIT_COMMIT = scmVars.GIT_COMMIT
                }
                sh '''
                    echo "================ REPOSITORY INFORMATION ================"
                    echo "Repository URL : $(git config --get remote.origin.url)"
                    echo "Branch         : ${GIT_BRANCH}"
                    echo "Commit         : $(git rev-parse --short HEAD)"
                    git log -1 --pretty=format:'Author         : %an%nMessage        : %s%nDate           : %cd%n'
                    echo "----------------- Checkout status -----------------"
                    git status
                    echo "----------------- Repository contents -----------------"
                    ls -la
                '''
            }
        }

        // ------------------------------------------------------------- 2
        stage('Code Build') {
            agent {
                docker {
                    image 'python:3.11-slim'
                    args '-e HOME=/tmp'
                    reuseNode true
                }
            }
            steps {
                sh '''
                    python --version
                    for svc in $SERVICES; do
                        echo "================ Building $svc ================"
                        python -m venv services/$svc/.venv
                        services/$svc/.venv/bin/pip install --no-cache-dir -q --upgrade pip
                        services/$svc/.venv/bin/pip install --no-cache-dir \
                            -r services/$svc/requirements.txt -r services/$svc/requirements-dev.txt
                        services/$svc/.venv/bin/python -m compileall -q services/$svc/app.py
                        echo "$svc build: SUCCESS"
                    done
                '''
            }
            post {
                failure { echo 'BUILD FAILED - remaining stages will not run.' }
            }
        }

        // ------------------------------------------------------------- 3
        stage('Unit Testing') {
            agent {
                docker {
                    image 'python:3.11-slim'
                    args '-e HOME=/tmp'
                    reuseNode true
                }
            }
            steps {
                sh '''
                    rm -rf reports && mkdir -p reports
                    for svc in $SERVICES; do
                        echo "================ Unit tests: $svc ================"
                        (cd services/$svc && SKIP_DB_INIT=1 .venv/bin/python -m pytest tests -v \
                            --junitxml=../../reports/unit-$svc.xml)
                    done
                '''
            }
            post {
                always  { junit testResults: 'reports/unit-*.xml', allowEmptyResults: true }
                failure { echo 'UNIT TESTS FAILED - images will not be built.' }
            }
        }

        // ------------------------------------------------------------- 4
        stage('Docker Image Creation') {
            steps {
                script {
                    docker.withRegistry('https://index.docker.io/v1/', 'dockerhub-creds') {
                        env.SERVICES.split(' ').each { svc ->
                            def image = docker.build("${env.DOCKERHUB_USER}/ministore-${svc}:${env.IMAGE_TAG}",
                                                     "services/${svc}")
                            image.push()            // push v<build-number>
                            image.push('latest')    // also push latest
                        }
                    }
                }
                sh 'docker images | grep ministore- | head -20'
            }
        }

        // ------------------------------------------------------------- 5
        stage('Functional Testing (Selenium)') {
            environment {
                IMAGE_PREFIX = "${DOCKERHUB_USER}"
                COMPOSE_PROJECT_NAME = 'ministore-ft'
                DEMO_FAILURE = "${params.DEMO_SELENIUM_FAILURE}"
            }
            steps {
                sh '''
                    mkdir -p reports/functional reports/screenshots
                    docker compose up -d
                    echo "Waiting for all services and the Selenium Grid to become healthy..."
                    READY=no
                    for i in $(seq 1 40); do
                        if docker compose exec -T frontend python -c "import urllib.request as u; [u.urlopen(x, timeout=3) for x in ('http://localhost:5000/health', 'http://user-service:5001/health', 'http://product-service:5002/health')]" >/dev/null 2>&1 \
                           && docker compose exec -T selenium curl -sf http://localhost:4444/status >/dev/null 2>&1; then
                            READY=yes; echo "Environment ready (frontend, user-service, product-service, selenium)"; break
                        fi
                        sleep 3
                    done
                    if [ "$READY" != "yes" ]; then
                        echo "Services did not become healthy in time"; docker compose ps -a; exit 1
                    fi
                    docker compose ps

                    docker run --rm --network ministore-ft_default \
                        -u "$(id -u):$(id -g)" -e HOME=/tmp \
                        -e APP_URL=http://frontend:5000 \
                        -e SELENIUM_URL=http://selenium:4444 \
                        -e DEMO_FAILURE="$DEMO_FAILURE" \
                        -v "$WORKSPACE":/w -w /w python:3.11-slim \
                        sh -c "pip install --user -q -r tests/functional/requirements.txt && \
                               python -m pytest tests/functional -v \
                               --junitxml=reports/functional.xml \
                               --html=reports/functional/report.html --self-contained-html"
                '''
            }
            post {
                always {
                    junit testResults: 'reports/functional.xml', allowEmptyResults: true
                    publishHTML(target: [
                        reportName: 'Selenium Functional Test Report',
                        reportDir: 'reports/functional', reportFiles: 'report.html',
                        keepAll: true, alwaysLinkToLastBuild: true, allowMissing: true
                    ])
                    archiveArtifacts artifacts: 'reports/screenshots/*.png', allowEmptyArchive: true
                }
                failure {
                    echo 'FUNCTIONAL TESTS FAILED - see screenshots in Build Artifacts. Deployment skipped.'
                    sh 'docker compose -p ministore-ft ps -a || true'
                    sh 'docker compose -p ministore-ft logs --tail=40 user-service product-service frontend || true'
                }
                cleanup {
                    sh 'docker compose -p ministore-ft down -v --remove-orphans || true'
                }
            }
        }

        // ------------------------------------------------------------- 6
        stage('Kubernetes Deployment') {
            steps {
                sh '''
                    kubectl config current-context
                    kubectl apply -f k8s/namespace.yaml
                    kubectl apply -f k8s/postgres.yaml
                    kubectl -n $APP_NS rollout status deployment/postgres --timeout=180s

                    for svc in $SERVICES; do
                        sed -e "s#IMAGE_PREFIX#$DOCKERHUB_USER#g" -e "s#IMAGE_TAG#$IMAGE_TAG#g" k8s/$svc.yaml \
                            | kubectl apply -f -
                        kubectl -n $APP_NS annotate deployment/$svc --overwrite \
                            kubernetes.io/change-cause="Jenkins build #$BUILD_NUMBER - image $IMAGE_TAG"
                    done
                    kubectl apply -f k8s/hpa.yaml

                    for svc in $SERVICES; do
                        kubectl -n $APP_NS rollout status deployment/$svc --timeout=300s
                    done

                    echo "================ DEPLOYED RESOURCES ================"
                    kubectl -n $APP_NS get deployments,pods,services,hpa -o wide
                    kubectl get pv
                    kubectl -n $APP_NS get pvc
                    echo "================ IMAGES USED BY DEPLOYMENTS ================"
                    kubectl -n $APP_NS get deployments -o custom-columns=NAME:.metadata.name,IMAGE:.spec.template.spec.containers[0].image

                    NODE_IP=$(kubectl get nodes -o jsonpath='{.items[0].status.addresses[?(@.type=="InternalIP")].address}')
                    echo "================ SMOKE TEST ================"
                    curl -sf http://$NODE_IP:30080/health && echo
                    curl -sf http://$NODE_IP:30080/ | grep -o '<title>.*</title>'
                '''
            }
        }

        // ------------------------------------------------------------- 7
        stage('Prometheus / Grafana') {
            steps {
                sh '''
                    helm repo add prometheus-community https://prometheus-community.github.io/helm-charts || true
                    helm repo update
                    helm upgrade --install monitoring prometheus-community/kube-prometheus-stack \
                        --namespace $MON_NS --create-namespace \
                        -f monitoring/values.yaml --wait --timeout 15m
                    kubectl apply -f monitoring/servicemonitor.yaml
                    kubectl apply -f monitoring/dashboard-configmap.yaml
                    echo "================ MONITORING COMPONENTS ================"
                    kubectl -n $MON_NS get pods,svc
                    kubectl -n $MON_NS get servicemonitor
                '''
            }
        }

        // ------------------------------------------------------------- 8
        stage('Cleanup') {
            steps {
                script {
                    // Verification window: the pipeline pauses here. Cleanup starts automatically when the
                    // delay ends, or earlier if you click "Continue". Tick KEEP_RUNNING to skip cleanup.
                    def keepRunning = false
                    try {
                        timeout(time: params.CLEANUP_DELAY_MINUTES.toInteger(), unit: 'MINUTES') {
                            keepRunning = input(
                                message: "Verify the application and monitoring now. Cleanup starts automatically in ${params.CLEANUP_DELAY_MINUTES} minute(s).",
                                ok: 'Continue',
                                parameters: [booleanParam(name: 'KEEP_RUNNING', defaultValue: false,
                                             description: 'Tick to SKIP cleanup and keep everything running')])
                        }
                    } catch (err) {
                        echo "Verification window of ${params.CLEANUP_DELAY_MINUTES} minute(s) is over - starting cleanup."
                    }

                    if (keepRunning) {
                        echo 'KEEP_RUNNING selected - cleanup skipped, application and monitoring left running.'
                        currentBuild.description = 'Cleanup skipped (kept running)'
                        return
                    }

                    sh '''
                        echo "================ Removing Docker containers ================"
                        docker compose -p ministore-ft down -v --remove-orphans || true
                        docker ps -a --filter "name=ministore" -q | xargs -r docker rm -f

                        echo "================ Removing local application images ================"
                        docker images --format '{{.Repository}}:{{.Tag}}' | grep 'ministore-' | xargs -r docker rmi -f
                        docker image prune -f

                        echo "================ Removing Kubernetes application resources ================"
                        kubectl -n $APP_NS delete hpa --all --ignore-not-found
                        kubectl -n $APP_NS delete deployments,services --all --ignore-not-found
                        kubectl -n $APP_NS delete pvc --all --ignore-not-found
                        kubectl delete pv ministore-postgres-pv --ignore-not-found
                        kubectl delete namespace $APP_NS --ignore-not-found

                        echo "================ Removing Prometheus and Grafana ================"
                        helm uninstall monitoring -n $MON_NS || true
                        kubectl delete namespace $MON_NS --ignore-not-found

                        echo "================ VERIFICATION ================"
                        kubectl get all -n $APP_NS 2>&1 || true
                        kubectl get all -n $MON_NS 2>&1 || true
                        kubectl get pv
                        docker images | grep ministore- || echo "No MiniStore images left on this host"
                        docker ps -a | grep ministore || echo "No MiniStore containers left on this host"
                    '''
                }
            }
        }
    }

    post {
        always  { sh 'docker logout || true' }
        success { echo "Pipeline finished successfully - images tagged ${env.IMAGE_TAG}" }
        failure { echo 'Pipeline failed - check the stage marked in red.' }
    }
}
