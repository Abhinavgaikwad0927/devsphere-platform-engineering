
const API_URL = "http://localhost:8000";

export interface DashboardStats {
  total_executions: number;
  successful_jobs: number;
  running_jobs: number;
  failed_jobs: number;
}

export async function getDashboardStats(): Promise<DashboardStats> {
  const response = await fetch(`${API_URL}/api/dashboard`);

  if (!response.ok) {
    throw new Error(`API request failed: ${response.status}`);
  }

  return response.json();
}

