# MLflow on Kubernetes with Amazon Aurora PostgreSQL

This project demonstrates deploying **MLflow** on a Kubernetes cluster using **Helm** with **Amazon Aurora PostgreSQL** as the backend store.

## Architecture

```
                  +----------------------+
                  |      MLflow UI       |
                  +----------+-----------+
                              |
                              |
                        Backend Store
                              |
                              v
          +--------------------------------------+
          | Amazon Aurora PostgreSQL             |
          | IAM Database Authentication Enabled  |
          +--------------------------------------+
```

## Tech Stack

- Kubernetes (kind)
- Helm
- MLflow
- Amazon Aurora PostgreSQL
- PostgreSQL
- AWS CLI
- kubectl
- Docker

---

# Prerequisites

Install the following tools:

- Docker
- kind
- kubectl
- Helm
- AWS CLI
- PostgreSQL Client (`psql`)

Configure AWS CLI:

```bash
aws configure
```

---

# 1. Create a Kubernetes Cluster

```bash
kind create cluster --name mlflow-prod-demo
```

Verify the cluster:

```bash
kubectl get nodes
```

---

# 2. Add the MLflow Helm Repository

```bash
helm repo add community-charts https://community-charts.github.io/helm-charts

helm repo update
```

Verify:

```bash
helm search repo mlflow
```

---

# 3. Provision an Amazon Aurora PostgreSQL Cluster

Create an **Amazon Aurora PostgreSQL** cluster with the following settings:

- Engine: Aurora PostgreSQL
- IAM Database Authentication: Enabled
- Public Access: Enabled (for demo purposes)
- Security Group allowing inbound traffic on **5432**

Export the cluster endpoint:

```bash
export RDSHOST=<your-aurora-cluster-endpoint>
```

Example:

```bash
export RDSHOST="mlflow-demo-postgres-database.cluster-xxxxxxxx.ap-south-1.rds.amazonaws.com"
```

---

# 4. Connect to Aurora

Generate an IAM authentication token:

```bash
TOKEN=$(aws rds generate-db-auth-token \
    --hostname $RDSHOST \
    --port 5432 \
    --username postgres \
    --region ap-south-1)
```

Connect using PostgreSQL:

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

# 5. Create the MLflow Database

Create a database:

```sql
CREATE DATABASE mlflow;
```

Create a database user:

```sql
CREATE ROLE mlflow_user LOGIN;
```

Grant access to the database:

```sql
GRANT ALL PRIVILEGES ON DATABASE mlflow TO mlflow_user;
```

Grant IAM authentication:

```sql
GRANT rds_iam TO mlflow_user;
```

Switch to the MLflow database:

```sql
\c mlflow
```

Grant schema permissions:

```sql
GRANT ALL ON SCHEMA public TO mlflow_user;

ALTER SCHEMA public OWNER TO mlflow_user;
```

---

# 6. Verify Database Access

Generate an IAM token for the MLflow user:

```bash
export DB_TOKEN=$(aws rds generate-db-auth-token \
    --hostname "$RDSHOST" \
    --port 5432 \
    --username mlflow_user \
    --region ap-south-1)
```

Verify the connection:

```bash
psql \
"host=$RDSHOST \
port=5432 \
dbname=mlflow \
user=mlflow_user \
password=$DB_TOKEN \
sslmode=require"
```

Successful login confirms that the database is ready for MLflow.

---

# 7. Deploy MLflow

Install MLflow using Helm:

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

# 8. Verify the Deployment

Check the pod status:

```bash
kubectl get pods -n mlflow
```

Example:

```
NAME                      READY   STATUS    RESTARTS   AGE
mlflow-xxxxxxxxxx-xxxxx   1/1     Running   0          2m
```

View MLflow logs:

```bash
kubectl logs <pod-name> -c mlflow -n mlflow
```

View database migration logs:

```bash
kubectl logs <pod-name> -c mlflow-db-migration -n mlflow
```

---

# 9. Access the MLflow UI

Forward port 5000:

```bash
kubectl port-forward pod/<pod-name> 5000:5000 -n mlflow
```

Open your browser:

```
http://localhost:5000
```

---

# Useful Commands

## List Helm Releases

```bash
helm list -n mlflow
```

## Uninstall MLflow

```bash
helm uninstall mlflow -n mlflow
```

## Check Pods

```bash
kubectl get pods -n mlflow
```

## Describe Pod

```bash
kubectl describe pod <pod-name> -n mlflow
```

## View MLflow Logs

```bash
kubectl logs <pod-name> -c mlflow -n mlflow
```

## View Database Migration Logs

```bash
kubectl logs <pod-name> -c mlflow-db-migration -n mlflow
```

---

# Project Structure

```
.
├── README.md
└── kubernetes/
```

---

# Future Improvements

- Configure Amazon S3 as the MLflow artifact store.
- Deploy on Amazon EKS.
- Use IAM Roles for Service Accounts (IRSA).
- Expose MLflow using an Ingress Controller.
- Add TLS termination.
- Integrate Prometheus and Grafana for monitoring.
- Implement GitOps using Argo CD.

---

# Notes

This guide uses **Amazon Aurora PostgreSQL with IAM Database Authentication**.

For this demo, an IAM authentication token is generated during deployment and supplied to the Helm chart as the database password.

Since IAM authentication tokens expire after approximately **15 minutes**, this deployment approach is intended for **learning and experimentation**. For production deployments, implement a credential refresh mechanism or use a supported long-lived credential strategy for the backend database.