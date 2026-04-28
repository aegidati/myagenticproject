# Mobile App

React Native app for the SaaS Platform.

## Architecture

- **src/**: React Native screens and components
- **app/**: Platform-specific entry points

## Features

- Same domain model as backend
- JWT authentication
- Studio / Company context
- Offline support (placeholder)

## Setup

```bash
npm install

# Android
npm run android

# iOS
npm run ios
```

## Authentication

Same JWT token format as web frontend.

## Multi-Tenant Model

Same 3-level model enforced on mobile.
