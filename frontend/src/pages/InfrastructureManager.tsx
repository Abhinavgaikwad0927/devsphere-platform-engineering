import TerraformPlanForm from "../components/TerraformPlanForm";
import { useCallback, useEffect, useState } from "react";

import {
  Layers,
  Clock,
  CheckCircle2,
  XCircle,
  RefreshCw,
  ShieldCheck,
} from "lucide-react";

import {
  getJobs,
  getApprovals,
} from "../services/api";

import type { Job } from "../types/job";

import type {
  Approval,
  ApprovalStatus,
} from "../types/approval";


type StatusFilter =
  | "all"
  | ApprovalStatus
  | "not-created";


export default function InfrastructureManager() {

  const [jobs, setJobs] = useState<Job[]>([]);

  const [approvals, setApprovals] = useState<Approval[]>([]);

  const [filter, setFilter] = useState<StatusFilter>("all");

  const [loading, setLoading] = useState(true);

  const [error, setError] = useState("");


  // ========================================
  // Load Infrastructure Data
  // ========================================

  const loadInfrastructure = useCallback(async () => {

    try {

      const [jobRecords, approvalRecords] =
        await Promise.all([
          getJobs(),
          getApprovals(),
        ]);

      setJobs(
        jobRecords.filter(
          (job) => job.job_type === "terraform",
        ),
      );

      setApprovals(approvalRecords);

      setError("");

    } catch (err) {

      setError(
        err instanceof Error
          ? err.message
          : "Unable to load infrastructure data.",
      );

    } finally {

      setLoading(false);

    }

  }, []);
const handlePlanCreated = useCallback(
  (job: Job) => {

    setJobs((previousJobs) => [
      job,
      ...previousJobs.filter(
        (existingJob) => existingJob.id !== job.id,
      ),
    ]);

    setFilter("all");

    void loadInfrastructure();

  },
  [loadInfrastructure],
);

  // ========================================
  // Automatic Refresh
  // ========================================

  useEffect(() => {

    let stopped = false;

    let timer: number | undefined;

    async function poll() {

      if (stopped) return;

      await loadInfrastructure();

      if (!stopped) {

        timer = window.setTimeout(poll, 3000);

      }

    }

    timer = window.setTimeout(poll, 0);

    return () => {

      stopped = true;

      window.clearTimeout(timer);

    };

  }, [loadInfrastructure]);


  // ========================================
  // Approval Mapping
  // ========================================

  const approvalMap = new Map(
    approvals.map(
      (approval) => [approval.job_id, approval],
    ),
  );


  // ========================================
  // Infrastructure Statistics
  // ========================================

  const totalRequests = jobs.length;

  const pendingApprovals = jobs.filter(
    (job) =>
      approvalMap.get(job.id)?.status === "pending",
  ).length;

  const approvedRequests = jobs.filter(
    (job) =>
      approvalMap.get(job.id)?.status === "approved",
  ).length;

  const rejectedRequests = jobs.filter(
    (job) =>
      approvalMap.get(job.id)?.status === "rejected",
  ).length;


  // ========================================
  // Filter Infrastructure Requests
  // ========================================

  const filteredJobs = jobs.filter((job) => {

    const approval = approvalMap.get(job.id);

    if (filter === "all") {

      return true;

    }

    if (filter === "not-created") {

      return !approval;

    }

    return approval?.status === filter;

  });


  // ========================================
  // Render Page
  // ========================================

  return (

    <div className="history-page">

      <div className="page-heading">

        <div>

          <p className="eyebrow">
            Infrastructure as Code
          </p>

          <h1>Infrastructure Manager</h1>

          <p className="subtitle">
            Manage Terraform infrastructure requests,
            execution status and approvals.
          </p>

        </div>

        <button
          className="secondary-button"
          onClick={() => void loadInfrastructure()}
        >

          <RefreshCw size={16} />

          Refresh

        </button>

      </div>


      {/* Security Notice */}

      <div className="infrastructure-notice">

        <ShieldCheck size={22} />

        <div>

          <strong>Local Sandbox Mode</strong>

          <p>
            Terraform planning is enabled.
            AWS provisioning, apply and destroy
            operations remain disabled.
          </p>

        </div>

      </div>


      {/* Infrastructure Statistics */}

      <div className="stats-grid infrastructure-stats">

        <div className="stat-card">

          <div className="stat-icon">

            <Layers size={22} />

          </div>

          <p>Total Requests</p>

          <h2>{totalRequests}</h2>

        </div>


        <div className="stat-card">

          <div className="stat-icon">

            <Clock size={22} />

          </div>

          <p>Pending Approvals</p>

          <h2>{pendingApprovals}</h2>

        </div>


        <div className="stat-card">

          <div className="stat-icon">

            <CheckCircle2 size={22} />

          </div>

          <p>Approved Requests</p>

          <h2>{approvedRequests}</h2>

        </div>


        <div className="stat-card">

          <div className="stat-icon">

            <XCircle size={22} />

          </div>

          <p>Rejected Requests</p>

          <h2>{rejectedRequests}</h2>

        </div>

      </div>


      {/* Error State */}

      {error && (

        <div className="error-message">

          {error}

        </div>

      )}

<TerraformPlanForm
  onCreated={handlePlanCreated}
/>
      {/* Infrastructure Requests */}

      <section className="panel">

        <div className="infrastructure-table-heading">

          <div>

            <h2>Infrastructure Requests</h2>

            <p className="subtitle">
              Recent Terraform jobs and approval decisions.
              Statistics cover the loaded records only.
            </p>

          </div>

          <select
            className="infrastructure-filter"
            aria-label="Filter approval status"
            value={filter}
            onChange={(event) =>
              setFilter(event.target.value as StatusFilter)
            }
          >

            <option value="all">
              All Statuses
            </option>

            <option value="pending">
              Pending Approval
            </option>

            <option value="approved">
              Approved
            </option>

            <option value="rejected">
              Rejected
            </option>

            <option value="not-created">
              No Approval Record
            </option>

          </select>

        </div>


        {loading ? (

          <p>Loading infrastructure requests...</p>

        ) : filteredJobs.length === 0 ? (

          <div className="infrastructure-empty">

            <Layers size={36} />

            <h3>No infrastructure requests found</h3>

            <p>
              No requests match the selected filter.
            </p>

          </div>

        ) : (

          <div className="table-wrapper">

            <table className="jobs-table">

              <thead>

                <tr>

                  <th>Request Name</th>

                  <th>Environment</th>

                  <th>Execution</th>

                  <th>Approval</th>

                  <th>Created At</th>

                </tr>

              </thead>

              <tbody>

                {filteredJobs.map((job) => {

                  const approval = approvalMap.get(job.id);

                  return (

                    <tr key={job.id}>

                      <td>{job.name}</td>

                      <td>{job.environment}</td>

                      <td>

                        <span
                          className={`job-status ${job.status}`}
                        >

                          {job.status}

                        </span>

                      </td>

                      <td>

                        <span
                          className={
                            `approval-status ${
                              approval?.status ?? "not-created"
                            }`
                          }
                        >

                          {approval?.status ?? "No record"}

                        </span>

                      </td>

                      <td>

                        {new Date(
                          job.created_at,
                        ).toLocaleString()}

                      </td>

                    </tr>

                  );

                })}

              </tbody>

            </table>

          </div>

        )}

      </section>

    </div>

  );

}

