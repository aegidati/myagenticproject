/**
 * Shared authentication utilities.
 * 
 * JWT validation, token parsing, etc.
 */

import { JWTClaims } from "@saas/shared-types";

export function parseJWT(token: string): JWTClaims | null {
  try {
    const parts = token.split(".");
    if (parts.length !== 3) return null;

    const decoded = JSON.parse(atob(parts[1]));
    return decoded as JWTClaims;
  } catch {
    return null;
  }
}

export function isTokenExpired(token: string): boolean {
  const claims = parseJWT(token);
  if (!claims) return true;

  const now = Math.floor(Date.now() / 1000);
  return claims.exp < now;
}

export function hasRole(claims: JWTClaims, role: string): boolean {
  return claims.roles.includes(role as any);
}
