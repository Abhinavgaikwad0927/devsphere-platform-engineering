
import { useCallback, useEffect, useState } from "react";
import { RefreshCw, Terminal } from "lucide-react";
import { getJobs } from "../services/api";
import type { Job } from "../types/job";
import JobForm from "../components/JobForm";

export default function History() {
  const [jobs, setJobs] = useState<Job[]>([]);
  const [selectedId, setSelectedId] =
    useState<string | null>(null);

  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  const loadJobs = useCallback(async () => {
    try {
      const data = await getJobs();

      setJobs(data);
      setError("");
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to load jobs"
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
  const initialLoad = window.setTimeout(() => {
    void loadJobs();
  }, 0);

  const interval = window.setInterval(() => {
    void loadJobs();
  }, 2000);

  return () => {
    window.clearTimeout(initialLoad);
    window.clearInterval(interval);
  };
}, [loadJobs]);

  const selectedJob = jobs.find(
    (job) => job.id === selectedId
  );

  return (
    <div className="history-page">
      <div className="page-heading">
        <div>
          <p className="eyebrow">EXECUTIONS</p>
          <h1>Execution History</h1>
          <p className="subtitle">
            Submit, monitor and inspect platform jobs.
          </p>
        </div>

        <button
          className="secondary-button"
          onClick={() => void loadJobs()}
        >
          <RefreshCw size={16} />
          Refresh
        </button>
      </div>

      <JobForm onCreated={() => void loadJobs()} />

      <section className="panel">
        <h3>Recent Executions</h3>

        <p className="subtitle">
          Automatically refreshes every 2 seconds.
        </p>

        {error && (
          <div className="error-message">{error}</div>
        )}

        {loading ? (
          <p>Loading jobs...</p>
        ) : (
          <div className="table-wrapper">
            <table className="jobs-table">
              <thead>
                <tr>
                  <th>Job Name</th>
                  <th>Type</th>
                  <th>Environment</th>
                  <th>Status</th>
                  <th>Created</th>
                  <th>Action</th>
                </tr>
              </thead>

              <tbody>
                {jobs.map((job) => (
                  <tr key={job.id}>
                    <td>{job.name}</td>
                    <td>{job.job_type}</td>
                    <td>{job.environment}</td>
                    <td>
                      <span className={`job-status ${job.status}`}>
                        {job.status}
                      </span>
                    </td>
                    <td>
                      {new Date(job.created_at).toLocaleString()}
                    </td>
                    <td>
                      <button
                        className="secondary-button"
                        onClick={() => setSelectedId(job.id)}
                      >
                        <Terminal size={15} />
                        Logs
                      </button>
                    </td>
                  </tr>
                ))}

                {jobs.length === 0 && (
                  <tr>
                    <td colSpan={6}>No executions found.</td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {selectedJob && (
        <section className="panel">
          <div className="logs-heading">
            <div>
              <h3>Execution Logs</h3>
              <p className="subtitle">{selectedJob.name}</p>
            </div>

            <button
              className="secondary-button"
              onClick={() => setSelectedId(null)}
            >
              Close
            </button>
          </div>

          <pre className="execution-logs">
            {selectedJob.logs || "Waiting for execution logs..."}
          </pre>
        </section>
      )}
    </div>
  );
}

