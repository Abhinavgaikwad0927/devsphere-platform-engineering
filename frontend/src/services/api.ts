
import type { Job, JobCreate } from "../types/job";

import type {
  Approval,
  ApprovalDecision,
  ApprovalFilters,
  TerraformJobCreate,
} from "../types/approval";


const API_URL = (
  import.meta.env.VITE_API_URL ||
  "http://localhost:8000"
).replace(/\/+$/, "");


// ========================================
// Dashboard Types
// ========================================

export interface DashboardStats {
  total_executions: number;
  successful_jobs: number;
  running_jobs: number;
  failed_jobs: number;
  pending_jobs: number;
}


// ========================================
// Jenkins Types
// ========================================

export interface JenkinsHealth {
  connected: boolean;
  jenkins_url: string;
}


// ========================================
// API Error Handling
// ========================================

export class ApiError extends Error {
  readonly status: number;
  readonly details: unknown;

  constructor(
    message: string,
    status: number,
    details?: unknown,
  ) {
    super(message);

    this.name = "ApiError";
    this.status = status;
    this.details = details;
  }
}


function getErrorMessage(
  details: unknown,
  status: number,
): string {

  if (typeof details === "string") {
    return details;
  }

  if (Array.isArray(details)) {
    const messages = details.map((item: unknown) => {

      if (
        typeof item === "object" &&
        item !== null &&
        "msg" in item &&
        typeof item.msg === "string"
      ) {
        return item.msg;
      }

      return "Invalid request";
    });

    if (messages.length > 0) {
      return messages.join("; ");
    }
  }

  return `API request failed: ${status}`;
}


// ========================================
// Generic HTTP Request
// ========================================

async function request<T>(
  endpoint: string,
  options: RequestInit = {},
): Promise<T> {

  const headers = new Headers(options.headers);

  if (options.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  headers.set("Accept", "application/json");

  let response: Response;

  try {
    response = await fetch(`${API_URL}${endpoint}`, {
      ...options,
      headers,
    });
  } catch (error) {

    if (
      error instanceof Error &&
      error.name === "AbortError"
    ) {
      throw error;
    }

    throw new ApiError(
      "Unable to connect to the DevSphere backend.",
      0,
    );
  }

  if (!response.ok) {

    let details: unknown;

    try {
      const body = await response.json();

      details = body.detail ?? body;

    } catch {
      details = undefined;
    }

    throw new ApiError(
      getErrorMessage(details, response.status),
      response.status,
      details,
    );
  }

  return response.json() as Promise<T>;
}


// ========================================
// Dashboard API
// ========================================

export function getDashboardStats(): Promise<DashboardStats> {

  return request<DashboardStats>(
    "/api/dashboard",
  );
}


// ========================================
// Job Management API
// ========================================

export function getJobs(
  skip = 0,
  limit = 100,
): Promise<Job[]> {

  const params = new URLSearchParams({
    skip: String(skip),
    limit: String(limit),
  });

  return request<Job[]>(
    `/api/jobs?${params.toString()}`,
  );
}


export function getJob(
  jobId: string,
): Promise<Job> {

  return request<Job>(
    `/api/jobs/${encodeURIComponent(jobId)}`,
  );
}


export function createJob(
  data: JobCreate,
): Promise<Job> {

  return request<Job>("/api/jobs", {
    method: "POST",
    body: JSON.stringify(data),
  });
}


// ========================================
// Jenkins API
// ========================================

export function getJenkinsHealth(): Promise<JenkinsHealth> {

  return request<JenkinsHealth>(
    "/api/jenkins/health",
  );
}


// ========================================
// Terraform API
// ========================================

export function createTerraformJob(
  data: TerraformJobCreate,
): Promise<Job> {

  return request<Job>("/api/jobs", {
    method: "POST",
    body: JSON.stringify(data),
  });
}


// ========================================
// Approval API
// ========================================

export function getApprovals(
  filters: ApprovalFilters = {},
): Promise<Approval[]> {

  const params = new URLSearchParams();

  if (filters.status !== undefined) {
    params.set("status", filters.status);
  }

  params.set("skip", String(filters.skip ?? 0));
  params.set("limit", String(filters.limit ?? 100));

  return request<Approval[]>(
    `/api/approvals?${params.toString()}`,
  );
}


export function getApproval(
  approvalId: string,
): Promise<Approval> {

  return request<Approval>(
    `/api/approvals/${encodeURIComponent(approvalId)}`,
  );
}


export async function getApprovalByJob(
  jobId: string,
): Promise<Approval | null> {

  try {
    return await request<Approval>(
      `/api/approvals/job/${encodeURIComponent(jobId)}`,
    );

  } catch (error) {

    if (
      error instanceof ApiError &&
      error.status === 404
    ) {
      return null;
    }

    throw error;
  }
}


export function reviewApproval(
  approvalId: string,
  decision: ApprovalDecision,
): Promise<Approval> {

  return request<Approval>(
    `/api/approvals/${encodeURIComponent(approvalId)}/review`,
    {
      method: "POST",
      body: JSON.stringify(decision),
    },
  );
}

