
export type JobType =
  | "pipeline"
  | "terraform"
  | "ansible"
  | "kubernetes";

export type Environment = "dev" | "qa" | "prod";

export type JobStatus =
  | "pending"
  | "running"
  | "success"
  | "failed";

export interface JobCreate {
  name: string;
  job_type: JobType;
  environment: Environment;
  parameters: Record<string, unknown>;
}

export interface Job extends JobCreate {
  id: string;
  status: JobStatus;
  logs: string | null;
  created_at: string;
  started_at: string | null;
  completed_at: string | null;
}

