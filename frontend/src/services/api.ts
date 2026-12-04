
import type { Job, JobCreate } from "../types/job";

const API_URL =
  import.meta.env.VITE_API_URL ||
  "http://localhost:8000";

export interface DashboardStats {
  total_executions: number;
  successful_jobs: number;
  running_jobs: number;
  failed_jobs: number;
  pending_jobs: number;
}

export interface JenkinsHealth {
  connected: boolean;
  jenkins_url: string;
}

async function request<T>(
  endpoint: string,
  options?: RequestInit
): Promise<T> {

  const response = await fetch(
    `${API_URL}${endpoint}`,
    {
      ...options,
      headers: {
        "Content-Type": "application/json",
        ...options?.headers,
      },
    }
  );

  if (!response.ok) {
    throw new Error(
      `API request failed: ${response.status}`
    );
  }

  return response.json();
}

export function getDashboardStats():
  Promise<DashboardStats> {

  return request("/api/dashboard");
}

export function getJobs(): Promise<Job[]> {
  return request("/api/jobs");
}

export function getJob(id: string): Promise<Job> {
  return request(
    `/api/jobs/${encodeURIComponent(id)}`
  );
}

export function createJob(
  data: JobCreate
): Promise<Job> {

  return request("/api/jobs", {
    method: "POST",
    body: JSON.stringify(data),
  });
}

export function getJenkinsHealth():
  Promise<JenkinsHealth> {

  return request("/api/jenkins/health");
}

