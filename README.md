# MLflow Deployment

This repository demonstrates multiple ways to deploy and use **MLflow**, starting from a simple local installation to a production-style Kubernetes deployment using **Amazon Aurora PostgreSQL** as the backend store.

The goal is to understand how MLflow evolves from a single-user development environment to a scalable deployment suitable for teams.

---

# Architecture

```text
                        +----------------------+
                        |     MLflow UI        |
                        +----------+-----------+
                                   |
                                   |
                           Backend Store
                                   |
             +---------------------+----------------------+
             |                                            |
             |                                            |
     SQLite Database                         Amazon Aurora PostgreSQL
      (Local Development)                 (Production Deployment)

                                   |
                                   |
                           Artifact Store
                                   |
             +---------------------+----------------------+
             |                                            |
             |                                            |
       Local File System                             Amazon S3
```

---

# Tech Stack

- MLflow
- Kubernetes (kind)
- Helm
- Amazon Aurora PostgreSQL
- PostgreSQL
- Docker
- AWS CLI
- kubectl
- psql

---

# Deployment Options

| Deployment | Backend Store | Artifact Store | Purpose |
|------------|---------------|----------------|----------|
| Local Python | SQLite | Local Filesystem | Learn MLflow basics |
| Kubernetes (kind) | SQLite | Local Filesystem | Learn Kubernetes & Helm |
| Kubernetes + Amazon Aurora PostgreSQL | Aurora PostgreSQL | Local Filesystem (can later be replaced with S3) | Production-style deployment |

---

# Option 1 – Local Installation (Python)

## Create a Virtual Environment

```bash
python3 -m venv .venv

source .venv/bin/activate
```

## Install MLflow

```bash
pip install mlflow
```

Verify installation.

```bash
mlflow --version
```

## Start the MLflow UI

```bash
mlflow ui
```

Or

```bash
mlflow ui --host 0.0.0.0 --port 5000
```

Open

```
http://localhost:5000
```

## Log Your First Experiment

```python
import mlflow

with mlflow.start_run():
    mlflow.log_param("learning_rate", 0.001)
    mlflow.log_param("epochs", 10)

    mlflow.log_metric("accuracy", 0.96)
    mlflow.log_metric("loss", 0.08)
```

Refresh the browser to see the experiment.

---

# Option 2 – Deploy MLflow on Kubernetes using SQLite

## Create a Kubernetes Cluster

```bash
kind create cluster --name mlflow-demo
```

Verify the cluster.

```bash
kubectl get nodes
```

## Add the Helm Repository

```bash
helm repo add community-charts https://community-charts.github.io/helm-charts

helm repo update
```

Verify.

```bash
helm search repo mlflow
```

## Install MLflow

```bash
helm install mlflow community-charts/mlflow \
  --namespace mlflow \
  --create-namespace
```

Verify.

```bash
kubectl get pods -n mlflow
```

## Access the UI

```bash
kubectl port-forward svc/mlflow 5000:5000 -n mlflow
```

Open

```
http://localhost:5000
```

---

# Option 3 – Deploy MLflow with Amazon Aurora PostgreSQL

This deployment uses an external PostgreSQL backend for MLflow.

---

## Prerequisites

Install:

- Docker
- kind
- kubectl
- Helm
- AWS CLI
- PostgreSQL Client (`psql`)

Configure AWS.

```bash
aws configure
```

---

## Create a Kubernetes Cluster

```bash
kind create cluster --name mlflow-prod-demo
```

Verify.

```bash
kubectl get nodes
```

---

## Add the Helm Repository

```bash
helm repo add community-charts https://community-charts.github.io/helm-charts

helm repo update
```

---

## Create an Amazon Aurora PostgreSQL Cluster

Create an Aurora PostgreSQL cluster with:

- IAM Database Authentication Enabled
- Public Access Enabled (Demo Only)
- Security Group allowing PostgreSQL (5432)

Export the cluster endpoint.

```bash
export RDSHOST=<your-cluster-endpoint>
```

Example

```bash
export RDSHOST="mlflow-demo-postgres-database.cluster-xxxxxxxx.ap-south-1.rds.amazonaws.com"
```

---

## Connect to Aurora

Generate an IAM authentication token.

```bash
TOKEN=$(aws rds generate-db-auth-token \
    --hostname $RDSHOST \
    --port 5432 \
    --username postgres \
    --region ap-south-1)
```

Connect.

```bash
psql \
"host=$RDSHOST \
port=5432 \
dbname=postgres \
user=postgres \
password=$TOKEN \
sslmode=require"
```

---

## Create the MLflow Database

```sql
CREATE DATABASE mlflow;

CREATE ROLE mlflow_user LOGIN;

GRANT ALL PRIVILEGES ON DATABASE mlflow TO mlflow_user;

GRANT rds_iam TO mlflow_user;
```

Switch to the MLflow database.

```sql
\c mlflow
```

Grant schema permissions.

```sql
GRANT ALL ON SCHEMA public TO mlflow_user;

ALTER SCHEMA public OWNER TO mlflow_user;
```

---

## Verify Database Connectivity

Generate an IAM authentication token for the MLflow user.

```bash
export DB_TOKEN=$(aws rds generate-db-auth-token \
    --hostname "$RDSHOST" \
    --port 5432 \
    --username mlflow_user \
    --region ap-south-1)
```

Verify login.

```bash
psql \
"host=$RDSHOST \
port=5432 \
dbname=mlflow \
user=mlflow_user \
password=$DB_TOKEN \
sslmode=require"
```

---

## Deploy MLflow

```bash
helm install mlflow community-charts/mlflow \
  --namespace mlflow \
  --create-namespace \
  --set backendStore.databaseMigration=true \
  --set backendStore.postgres.enabled=true \
  --set backendStore.postgres.host="$RDSHOST" \
  --set backendStore.postgres.port=5432 \
  --set backendStore.postgres.database=mlflow \
  --set backendStore.postgres.user=mlflow_user \
  --set-string backendStore.postgres.password="$DB_TOKEN"
```

---

## Verify the Deployment

```bash
kubectl get pods -n mlflow
```

Expected output

```text
NAME                      READY   STATUS    RESTARTS   AGE
mlflow-xxxxxxxxxx-xxxxx   1/1     Running   0          2m
```

View logs.

```bash
kubectl logs <pod-name> -c mlflow -n mlflow
```

View database migration logs.

```bash
kubectl logs <pod-name> -c mlflow-db-migration -n mlflow
```

---

## Access MLflow

```bash
kubectl port-forward svc/mlflow 5000:5000 -n mlflow
```

Open

```
http://localhost:5000
```

---

# Useful Commands

### List Pods

```bash
kubectl get pods -n mlflow
```

### Describe Pod

```bash
kubectl describe pod <pod-name> -n mlflow
```

### View MLflow Logs

```bash
kubectl logs <pod-name> -c mlflow -n mlflow
```

### View Database Migration Logs

```bash
kubectl logs <pod-name> -c mlflow-db-migration -n mlflow
```

### Port Forward

```bash
kubectl port-forward svc/mlflow 5000:5000 -n mlflow
```

### List Helm Releases

```bash
helm list -n mlflow
```

### Uninstall MLflow

```bash
helm uninstall mlflow -n mlflow
```

---

# Project Structure

```text
.
├── README.md
├── kubernetes/
├── manifests/
└── screenshots/
```

---

# Future Improvements

- Configure Amazon S3 as the MLflow artifact store.
- Deploy on Amazon EKS.
- Configure an Ingress Controller.
- Enable HTTPS using cert-manager.
- Implement IAM Roles for Service Accounts (IRSA).
- Integrate Prometheus and Grafana.
- Deploy using Argo CD (GitOps).
- Add CI/CD using GitHub Actions.

---

# Notes

This project uses **Amazon Aurora PostgreSQL with IAM Database Authentication**.

Since Aurora IAM authentication generates short-lived authentication tokens (approximately 15 minutes), a fresh IAM token is generated during deployment and passed to the Helm chart as the database password.

For production environments, a more robust authentication strategy should be used, such as automated credential rotation or an authentication mechanism capable of refreshing database credentials without requiring a Helm upgrade.