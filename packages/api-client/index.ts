/**
 * HTTP API client for backend communication.
 * 
 * Placeholder: client will be generated or manually maintained.
 * Supports multi-tenant context: studio_id, company_id in headers.
 */

import axios, { AxiosInstance } from "axios";

export class APIClient {
  private client: AxiosInstance;
  private token?: string;
  private studioId?: string;
  private companyId?: string;

  constructor(baseURL: string) {
    this.client = axios.create({
      baseURL,
      headers: {
        "Content-Type": "application/json",
      },
    });

    // Add JWT token to requests
    this.client.interceptors.request.use((config) => {
      if (this.token) {
        config.headers.Authorization = `Bearer ${this.token}`;
      }
      if (this.studioId) {
        config.headers["X-Studio-ID"] = this.studioId;
      }
      if (this.companyId) {
        config.headers["X-Company-ID"] = this.companyId;
      }
      return config;
    });
  }

  setToken(token: string) {
    this.token = token;
  }

  setContext(studioId: string, companyId?: string) {
    this.studioId = studioId;
    this.companyId = companyId;
  }

  async healthCheck(): Promise<{ status: string }> {
    const { data } = await this.client.get("/health");
    return data;
  }

  // Additional API methods will be added here
}
