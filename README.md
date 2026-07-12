# MLflow Production Deployment on Kubernetes with Amazon Aurora PostgreSQL

## Overview

This project demonstrates deploying MLflow on Kubernetes using:

- Kubernetes (kind)
- Helm
- Amazon Aurora PostgreSQL
- IAM Database Authentication
- Amazon S3 (Artifact Store)
- AWS CLI
- PostgreSQL

---

# Architecture

```
                    +--------------------+
                    |     MLflow UI      |
                    +----------+---------+
                               |
                               |
                        Backend Store
                               |
                               v
                  Amazon Aurora PostgreSQL
                    (IAM Authentication)

                               |

                    Artifact Store (S3)
```

---

# Prerequisites

- Docker
- kind
- kubectl
- Helm
- AWS CLI configured
- PostgreSQL client (psql)

---

# Step 1 - Create Kubernetes Cluster

```bash
kind create cluster --name mlflow-prod-demo
```

Verify:

```bash
kubectl get nodes
```

---

# Step 2 - Install Helm Repository

```bash
helm repo add community-charts https://community-charts.github.io/helm-charts
helm repo update
```

Verify

```bash
helm search repo mlflow
```

---

# Step 3 - Create Aurora PostgreSQL Cluster

Create an Aurora PostgreSQL cluster from AWS Console.

Important settings

- Engine: Aurora PostgreSQL
- IAM Database Authentication: Enabled
- Public Access: Enabled
- Security Group allows port 5432
- Region: ap-south-1

---

# Step 4 - Verify Connectivity

Export endpoint

```bash
export RDSHOST=<cluster-endpoint>
```

Generate IAM Token

```bash
TOKEN=$(aws rds generate-db-auth-token \
    --hostname $RDSHOST \
    --port 5432 \
    --username postgres \
    --region ap-south-1)
```

Connect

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

# Step 5 - Create MLflow Database

```sql
CREATE DATABASE mlflow;
```

Create user

```sql
CREATE ROLE mlflow_user LOGIN;
```

Grant privileges

```sql
GRANT ALL PRIVILEGES ON DATABASE mlflow TO mlflow_user;

\c mlflow

GRANT ALL ON SCHEMA public TO mlflow_user;

ALTER SCHEMA public OWNER TO mlflow_user;
```

---

# Step 6 - IAM Authentication

Aurora Free Tier enables IAM authentication.

Password authentication failed with

```
FATAL: PAM authentication failed
```

Checking memberships

```sql
SELECT
    r.rolname,
    ARRAY(
      SELECT b.rolname
      FROM pg_auth_members m
      JOIN pg_roles b
      ON b.oid = m.roleid
      WHERE m.member = r.oid
    ) AS memberships
FROM pg_roles r;
```

Grant IAM role

```sql
GRANT rds_iam TO mlflow_user;
```

Verify

```sql
SELECT
    r.rolname,
    ARRAY(
      SELECT b.rolname
      FROM pg_auth_members m
      JOIN pg_roles b
      ON b.oid = m.roleid
      WHERE m.member = r.oid
    ) AS memberships
FROM pg_roles r
WHERE r.rolname='mlflow_user';
```

Output

```
mlflow_user | {rds_iam}
```

---

# Step 7 - Verify IAM Login

Generate token

```bash
TOKEN=$(aws rds generate-db-auth-token \
    --hostname $RDSHOST \
    --port 5432 \
    --username mlflow_user \
    --region ap-south-1)
```

Connect

```bash
psql \
"host=$RDSHOST \
port=5432 \
dbname=mlflow \
user=mlflow_user \
password=$TOKEN \
sslmode=require"
```

---

# Step 8 - Install MLflow

Generate token

```bash
export DB_TOKEN=$(aws rds generate-db-auth-token \
    --hostname "$RDSHOST" \
    --port 5432 \
    --username mlflow_user \
    --region ap-south-1)
```

Deploy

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

# Step 9 - Verify Deployment

Pods

```bash
kubectl get pods -n mlflow
```

Describe

```bash
kubectl describe pod <pod-name> -n mlflow
```

Migration logs

```bash
kubectl logs <pod-name> \
-c mlflow-db-migration \
-n mlflow
```

Application logs

```bash
kubectl logs <pod-name> \
-c mlflow \
-n mlflow
```

---

# Step 10 - Port Forward

```bash
kubectl port-forward \
pod/<pod-name> \
5000:5000 \
-n mlflow
```

Open

```
http://localhost:5000
```

---

# Lessons Learned

## 1. Aurora IAM Authentication

Aurora PostgreSQL with IAM authentication does not accept traditional database passwords.

Instead, every connection requires a short-lived IAM authentication token generated using

```bash
aws rds generate-db-auth-token
```

---

## 2. PAM Authentication Failure

```
FATAL: PAM authentication failed
```

Cause

- IAM authentication enabled
- Static password used

Resolution

- Grant `rds_iam`
- Generate IAM token
- Connect using generated token

---

## 3. MLflow Community Chart Limitation

The Helm chart expects a static PostgreSQL password.

Passing an IAM token works for deployment but is **not production-ready** because IAM tokens expire after approximately 15 minutes.

A production deployment should instead use:

- Custom MLflow image
- Token refresh mechanism
- IRSA (Amazon EKS)
- AWS Secrets Manager
- External Secrets Operator

---

# Useful Commands

```bash
kubectl get pods -n mlflow

kubectl logs <pod> -c mlflow -n mlflow

kubectl logs <pod> -c mlflow-db-migration -n mlflow

helm list -n mlflow

helm uninstall mlflow -n mlflow

kubectl port-forward pod/<pod> 5000:5000 -n mlflow
```

---

# Tech Stack

- Kubernetes
- Helm
- MLflow
- Amazon Aurora PostgreSQL
- IAM Database Authentication
- PostgreSQL
- AWS CLI
- kind
- kubectl
