# CRM Roles & Permission Management System

A multi-tenant CRM backend with configurable, reusable permission templates and record-level lead visibility. Built as a hiring assignment to explore secure authorization, tenant isolation and dynamic permission management.

## 1. Project Overview

The application allows multiple organisations to manage their own users and leads independently. Organisation owners can create permission templates, configure what members are allowed to do, and assign templates to team members.

The system separates two authorization concerns:

- **Action permissions:** whether a user can view, create, edit, delete, export or assign leads.
- **Record visibility:** whether a user can access only leads assigned to them or all leads belonging to their organisation.

Permission templates are stored in the database. When an owner changes a template, its updated permissions are used on subsequent API requests; users do not need to obtain a new JWT.

## 2. Technology Stack

| Component | Technology |
|---|---|
| Language | Python |
| Backend | Django |
| API | Django REST Framework |
| Authentication | JWT (SimpleJWT) |
| Database | PostgreSQL |
| ORM | Django ORM |
| Version control | Git |

## 3. Core Features

### Organisation and membership management
- Create organisations and associate an owner with each organisation.
- Add team members to an organisation.
- Keep organisation data isolated.
- Scope membership operations to the relevant organisation.

### Configurable permission templates
- Create, view, update and delete organisation-specific templates.
- Configure permissions independently for each supported action.
- Assign a template to an organisation member.
- Apply template changes on subsequent requests without requiring JWT reauthentication.
- Prevent members from assigning permissions to themselves.

### Lead management
- List and search leads.
- Create, retrieve, update and delete leads.
- Assign leads to organisation members.
- Export visible leads as CSV.
- Apply action permissions and record visibility to relevant operations.

### Authorization and security
- Enforce authorization on the backend rather than relying on frontend controls.
- Scope lead and membership queries to the authenticated user's organisation.
- Restrict record access according to the member's visibility setting.
- Deny protected operations when the required permission is missing.
- Validate that a lead assignment target belongs to the same organisation.
- Apply visibility restrictions to lead exports as well as normal API responses.

## 4. Research and Design Decisions

The assignment called for exploring how CRM and SaaS applications approach roles, permissions and data visibility. The research covered Salesforce, Zoho CRM, HubSpot, Pipedrive and TeleCRM, as well as authorization and database concepts including RBAC, ABAC, relationship-based access control, multi-tenancy, PostgreSQL Row-Level Security and IDOR prevention.

The purpose was to understand the design concepts and apply suitable ideas to a focused CRM implementation, rather than reproduce the complete authorization model of any commercial CRM.

### Key findings applied to this project

**1. Action permissions and record visibility are different**

A user may be allowed to view leads but should not necessarily see every lead in the organisation. Therefore, the implementation checks both the requested action and the records the user is allowed to access.

**2. Fixed roles are less flexible than configurable permission templates**

Instead of hardcoding roles such as caller, manager or administrator, the application stores permission templates and their individual permission entries in the database. Owners can configure and reuse templates for their organisation.

**3. Tenant isolation must be enforced at the data-access layer**

Authentication alone does not establish access to an organisation's data. Queries are scoped using the authenticated user's organisation membership. This helps prevent insecure direct object reference (IDOR) issues, where a user attempts to access another tenant's records by changing an identifier in an API request.

**4. Authorization must be checked on every protected backend operation**

Hiding a button in a user interface is not sufficient security. The API independently checks permissions for operations such as editing, deleting, assigning and exporting leads.

### Architecture decisions

| Area | Decision |
|---|---|
| Permission model | Database-driven RBAC-style permission templates |
| Record visibility | Separate visibility setting on each template |
| Tenant isolation | Shared PostgreSQL tables with organisation-scoped records and queries |
| Permission evaluation | Central authorization service reads current database permissions |
| Record filtering | Central visibility-aware lead queryset |
| PostgreSQL RLS | Considered, but deferred in favour of Django-level authorization and queryset scoping for this assignment |

### Why permissions are read from the database

Embedding permissions in JWT claims would mean that a user's token could contain outdated permissions after an owner edits a template. This implementation instead resolves the user's membership and current template permissions from the database during API authorization. As a result, template updates take effect on subsequent requests without requiring a new access token.

## 5. Data Model

The main models are:

- **User:** application user account.
- **Organization:** tenant representing an independent organisation.
- **OrganizationMembership:** connects a user to an organisation and records whether they are its owner.
- **PermissionTemplate:** reusable permission configuration belonging to an organisation.
- **TemplatePermission:** an individual allowed/denied action stored against a template.
- **TemplateAssignment:** connects an organisation membership to its assigned template.
- **Lead:** a lead belonging to an organisation, with optional assignment to a member.

The database uses uniqueness constraints to prevent duplicate memberships, duplicate template names within an organisation and duplicate permission entries within a template.

## 6. Supported Permission Keys

| Permission key | Purpose |
|---|---|
| `view_leads` | View leads |
| `create_leads` | Create leads |
| `edit_leads` | Edit leads |
| `delete_leads` | Delete leads |
| `export_leads` | Export leads as CSV |
| `assign_leads` | Assign leads to members |

### Lead visibility options

| Value | Access |
|---|---|
| `assigned_only` | Only leads assigned to the logged-in member |
| `all` | All leads belonging to the member's organisation |

Organisation owners have full access within their organisation.

## 7. Local Setup

### Prerequisites

- Python installed
- PostgreSQL installed and running
- Git installed

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/YOUR_REPOSITORY_NAME.git
cd YOUR_REPOSITORY_NAME
```

### 2. Create and activate a virtual environment

On Windows CMD:

```cmd
python -m venv .venv
.venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Copy the example environment file:

```cmd
copy .env.example .env
```

Update `.env` with your local Django secret key and PostgreSQL database credentials. Do not commit `.env` or put real credentials in this README.

Create the PostgreSQL database specified in your environment configuration before running migrations.

### 5. Apply database migrations

```bash
cd backend
python manage.py migrate
```

### 6. Create an administrator account

```bash
python manage.py createsuperuser
```

### 7. Start the development server

```bash
python manage.py runserver
```

The API will be available at:

```text
http://127.0.0.1:8000/
```

Django Admin:

```text
http://127.0.0.1:8000/admin/
```

## 8. Authentication

The API uses JWT authentication.

Obtain an access and refresh token:

```http
POST /api/auth/token/
Content-Type: application/json
```

```json
{
  "username": "your_username",
  "password": "your_password"
}
```

Send the access token on protected requests:

```http
Authorization: Bearer YOUR_ACCESS_TOKEN
```

Refresh a token:

```http
POST /api/auth/token/refresh/
```

```json
{
  "refresh": "YOUR_REFRESH_TOKEN"
}
```

## 9. API Overview

The API is organised around authentication, organisations, permission templates and leads.

| Area | Endpoint |
|---|---|
| Obtain JWT | `POST /api/auth/token/` |
| Refresh JWT | `POST /api/auth/token/refresh/` |
| Organisations | `/api/organizations/` |
| Organisation members | `/api/organizations/{organization_id}/members/` |
| Permission templates | `/api/organizations/{organization_id}/templates/` |
| Template detail | `/api/organizations/{organization_id}/templates/{template_id}/` |
| Assign a member's template | `/api/organizations/{organization_id}/members/{membership_id}/template/` |
| Leads | `/api/organizations/{organization_id}/leads/` |
| Lead export | `/api/organizations/{organization_id}/leads/export/` |

All protected endpoints require authentication. The backend applies organisation membership, action permission and record visibility checks where relevant.

## 10. Running Tests

From the `backend` directory:

```bash
python manage.py test leads
```

The lead API tests cover authorization and visibility scenarios, including:

- Members seeing only their assigned leads.
- Owners seeing all leads in their organisation.
- Preventing access to another organisation's leads.
- Allowing and denying create, edit and delete operations based on permissions.
- Restricting lead assignment to members of the same organisation.
- Applying record visibility to CSV exports.
- Denying export when the member lacks permission.
- Applying template changes without reauthentication.
- Checking edit and delete authorization independently from view permission.

## 11. Demo Accounts

Create an administrator using `createsuperuser`, then use Django Admin or the organisation APIs to configure an organisation, add members, create permission templates and assign them.

Add the actual demo usernames and passwords here before submission if you create dedicated demo accounts. Do not publish passwords that are also used for personal or other accounts.

| Account | Purpose | Credentials |
|---|---|---|
| Organisation owner | Manage members and permission templates | Add demo credentials |
| Organisation member | Test assigned permissions and lead visibility | Add demo credentials |

## 12. Key Learnings and Challenges

- Designing tenant-aware database relationships and querysets.
- Separating action-level authorization from record-level visibility.
- Building reusable permission templates instead of hardcoded roles.
- Ensuring permission updates take effect without JWT reauthentication.
- Preventing cross-tenant access through object-level and queryset-level checks.
- Applying authorization consistently across CRUD, assignment and CSV export operations.
- Writing automated API tests for both permitted and denied actions.

## 13. Scope and Future Improvements

This project focuses on the backend authorization and lead-management APIs required to demonstrate the assignment's core concepts. Potential future improvements include:

- A React-based user interface for owners and team members.
- A dedicated demo-data seeding command.
- Additional visibility options and field-level permissions.
- PostgreSQL Row-Level Security as an additional database-level isolation layer.
- Deployment and production configuration.

## 14. Assignment Context

This project was developed as a full-stack developer intern hiring assignment. The implementation prioritises understandable authorization logic, tenant isolation, configurable permissions and automated backend testing.

The assignment also encouraged AI-assisted research and development. AI tools were used to support exploration, implementation planning, debugging and test design. Suggestions were reviewed against the requirements, tested, and refined during development. The final design and implementation decisions were evaluated through hands-on testing and iteration.
