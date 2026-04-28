# Web Frontend

React SPA for the SaaS Platform.

## Architecture

- **src/**: React components and pages
- **public/**: Static assets

## Features

- Multi-tenant aware
- JWT authentication
- Studio / Company context switching
- Responsive design

## Setup

```bash
npm install
npm run dev
```

## Authentication

JWT token from backend includes:
- `user_id`
- `studio_id`
- `current_company_id`
- `roles`

Frontend validates authorization before rendering.

## Multi-Tenant Context

UI must explicitly show current Studio and Company context.
Allows user to switch Company within current Studio.
