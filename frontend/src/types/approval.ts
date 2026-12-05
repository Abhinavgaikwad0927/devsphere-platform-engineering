
export type ApprovalStatus =
  | "pending"
  | "approved"
  | "rejected";

export type ApprovalDecisionType =
  | "approved"
  | "rejected";

export interface PlanSummary {
  template: "local-sandbox";
  environment: "dev";
  resources_to_add: number;
  resources_to_change: number;
  resources_to_destroy: number;
}

export interface Approval {
  id: string;
  job_id: string;
  status: ApprovalStatus;
  requested_by: string;
  reviewed_by: string | null;
  comments: string | null;
  plan_summary: PlanSummary;
  created_at: string;
  reviewed_at: string | null;
}

export interface ApprovalDecision {
  decision: ApprovalDecisionType;
  comments?: string | null;
}

export interface ApprovalFilters {
  status?: ApprovalStatus;
  skip?: number;
  limit?: number;
}

export interface TerraformParameters {
  action: "plan";
  template: "local-sandbox";
}

export interface TerraformJobCreate {
  name: string;
  job_type: "terraform";
  environment: "dev";
  parameters: TerraformParameters;
}

