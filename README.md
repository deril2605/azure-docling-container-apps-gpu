# Docling on Azure GPU with Azure Container Apps

This project shows a practical way to deploy `docling-serve` on Azure GPU-backed infrastructure using Azure Container Apps.  
The goal is to get a reusable, cloud-hosted document extraction endpoint and UI that you can test quickly and evolve later.

## What This Project Is Useful For

- Running OCR/document extraction workloads without managing raw VM infrastructure
- Exposing Docling as an internal API for downstream apps and pipelines
- Testing GPU-backed parsing speed and quality before moving to production

## Pros and Cons

### Pros
- Fast to stand up with managed Azure services
- Easier scaling and operations than self-managed Kubernetes
- Good path from prototype to production architecture

### Cons
- Cloud costs can rise quickly with GPU usage
- Initial Azure IAM/RBAC setup takes time
- Tuning performance and scaling often needs a few deployment iterations

## Local Setup with uv

Use `uv` to create and use the project environment:

```powershell
uv venv .venv
.\.venv\Scripts\Activate.ps1
uv sync
```

Run a quick auth check:

```powershell
uv run python test-azure-conn.py
```

## Setup

### 1. Create a Service Principal (App Registration)
Start in Azure App Registrations and create a new app.
![App registration home](images/app-reg-home.png)

Register the application.
![Register app](images/register-app-reg.png)

Copy the `Application (client) ID` and `Directory (tenant) ID`.
![App registration IDs](images/app-reg-ids.png)

### 2. Create Client Secret
Create a client secret and copy the **secret value** immediately.
![New client secret](images/new-client-secret.png)

### 3. Grant Subscription Access
Register/associate the app for your subscription context.
![Register subscription](images/reg-sub-azure-msft-app.png)

### 4. Assign RBAC Permissions
Add a role assignment for the service principal.
![Add role assignment](images/add-role-assgn.png)

Use `Contributor` (or least-privilege role set if you already know exact needs).
![Contributor role](images/contri-role.png)

Add your service principal as the member.
![Service principal member](images/serv-principal-member.png)

### 5. Configure Environment Variables
Create/update `.env`:

```env
AZURE_CLIENT_ID=xxx
AZURE_TENANT_ID=xxx
AZURE_CLIENT_SECRET=xxx
AZURE_SUBSCRIPTION_ID=xxx
AZURE_RESOURCE_GROUP=xxx
AZURE_LOCATION=eastus
```

### 6. Create Container Apps Environment and Container App
Run:

`C:\Users\deril\OneDrive\Desktop\Deril\Development\Azure\docling-azure-gpu-ca\create-docling-container-app.ipynb`

Container Apps Environment created:
![CAE](images/cae.png)

Container App created:
![CA](images/ca.png)

## Result

Docling docs endpoint:
![Docs](images/docs.png)

Docling UI:
![UI](images/ui.png)


