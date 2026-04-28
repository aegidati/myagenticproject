/**
 * Shared types: Platform / Studio / Company domain model.
 * 
 * These types are used across backend, web, and mobile.
 */

// Organizational levels
export type OrganizationLevel = "PLATFORM" | "STUDIO" | "COMPANY";

// Studio types
export enum StudioType {
  PROVIDER = "STUDIO_PROVIDER",
  SELF = "STUDIO_SELF",
}

// Billing modes
export enum BillingMode {
  STUDIO_PAYS = "STUDIO_PAYS",
  COMPANY_PAYS = "COMPANY_PAYS",
}

// RBAC Roles
export enum Role {
  // Platform level
  SUPERADMIN = "SUPERADMIN",
  // Studio level
  TENANT_OWNER = "TENANT_OWNER",
  TENANT_ADMIN = "TENANT_ADMIN",
  TENANT_MEMBER = "TENANT_MEMBER",
  // Company level
  SUBTENANT_ADMIN = "SUBTENANT_ADMIN",
  SUBTENANT_MEMBER = "SUBTENANT_MEMBER",
}

// JWT Claims
export interface JWTClaims {
  user_id: string;
  studio_id: string;
  current_company_id?: string;
  roles: Role[];
  exp: number;
}

// Placeholder types; to be expanded
export interface User {
  id: string;
  email: string;
}

export interface Studio {
  id: string;
  name: string;
  type: StudioType;
}

export interface Company {
  id: string;
  studio_id: string;
  vat_number: string;
  fiscal_code: string;
  billing_mode: BillingMode;
}
