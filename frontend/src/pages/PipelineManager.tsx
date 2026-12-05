
import { useEffect, useState, useCallback } from "react";

import {
  GitBranch,
  CheckCircle2,
  XCircle,
  Play,
  RefreshCw,
  Terminal,
} from "lucide-react";

import {
  createJob,
  getJobs,
  getJenkinsHealth,
} from "../services/api";

import type { Job } from "../types/job";


export default function PipelineManager() {

  const [jobs, setJobs] = useState<Job[]>([]);
  const [connected, setConnected] = useState(false);

  const [name, setName] = useState("");
  const [version, setVersion] = useState("1.0.0");

  const [selectedId, setSelectedId] =
    useState<string | null>(null);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");


  const loadPipelines = useCallback(async () => {

    try {

      const data = await getJobs();

      setJobs(
        data.filter(
          (job) => job.job_type === "pipeline"
        )
      );

    } catch {

      setError("Unable to load pipeline history.");

    }

    try {

      const health = await getJenkinsHealth();

      setConnected(health.connected);

    } catch {

      setConnected(false);

    }

  }, []);


  useEffect(() => {
  const initialLoad = window.setTimeout(() => {
    void loadPipelines();
  }, 0);

  const interval = window.setInterval(() => {
    void loadPipelines();
  }, 3000);

  return () => {
    window.clearTimeout(initialLoad);
    window.clearInterval(interval);
  };
}, [loadPipelines]);


  async function runPipeline(
    event: React.FormEvent<HTMLFormElement>
  ) {

    event.preventDefault();

    setLoading(true);
    setError("");

    try {

      const job = await createJob({

        name: name.trim(),

        job_type: "pipeline",

        environment: "dev",

        parameters: {
          application: "nginx",
          version: version.trim(),
        },

      });

      setSelectedId(job.id);
      setName("");

      await loadPipelines();

    } catch (err) {

      setError(
        err instanceof Error
          ? err.message
          : "Pipeline execution failed"
      );

    } finally {

      setLoading(false);

    }

  }


  const selectedJob = jobs.find(
    (job) => job.id === selectedId
  );


  const stats = [

    {
      title: "Total Pipelines",
      value: jobs.length,
      icon: GitBranch,
      className: "blue",
    },

    {
      title: "Successful",
      value: jobs.filter(
        (job) => job.status === "success"
      ).length,
      icon: CheckCircle2,
      className: "green",
    },

    {
      title: "Failed",
      value: jobs.filter(
        (job) => job.status === "failed"
      ).length,
      icon: XCircle,
      className: "red",
    },

  ];


  return (

    <div className="history-page">

      <div className="page-heading">

        <div>

          <p className="eyebrow">
            CI/CD AUTOMATION
          </p>

          <h1>Pipeline Manager</h1>

          <p className="subtitle">
            Launch and monitor Jenkins pipelines.
          </p>

        </div>

        <span
          className={`job-status ${
            connected ? "success" : "failed"
          }`}
        >
          Jenkins {connected
            ? "Connected"
            : "Disconnected"}
        </span>

      </div>


      {error && (
        <div className="error-message">
          {error}
        </div>
      )}


      <div className="stats-grid pipeline-stats">

        {stats.map((stat) => {

          const Icon = stat.icon;

          return (

            <div
              className="stat-card"
              key={stat.title}
            >

              <div
                className={`stat-icon ${stat.className}`}
              >
                <Icon size={21} />
              </div>

              <p>{stat.title}</p>

              <h2>{stat.value}</h2>

            </div>

          );

        })}

      </div>


      <section className="panel">

        <h3>Launch Pipeline</h3>

        <p className="subtitle">
          Execute the predefined Jenkins demo pipeline.
        </p>

        <form
          className="job-form"
          onSubmit={runPipeline}
        >

          <label>

            Pipeline Name

            <input
              value={name}
              onChange={(event) =>
                setName(event.target.value)
              }
              placeholder="Nginx Deployment"
              maxLength={200}
              required
            />

          </label>


          <label>

            Application

            <select>
              <option value="nginx">
                Nginx
              </option>
            </select>

          </label>


          <label>

            Environment

            <select>
              <option value="dev">
                Development
              </option>
            </select>

          </label>


          <label>

            Application Version

            <input
              value={version}
              onChange={(event) =>
                setVersion(event.target.value)
              }
              pattern="[0-9]+\.[0-9]+\.[0-9]+"
              maxLength={32}
              placeholder="1.0.0"
              required
            />

          </label>


          <button
            type="submit"
            className="primary-button pipeline-run"
            disabled={
              loading ||
              !connected ||
              !name.trim()
            }
          >

            <Play size={16} />

            {loading
              ? "Submitting..."
              : "Run Pipeline"}

          </button>

        </form>

      </section>


      <section className="panel">

        <div className="logs-heading">

          <h3>Pipeline Executions</h3>

          <button
            className="secondary-button"
            onClick={() => void loadPipelines()}
          >

            <RefreshCw size={14} />
            Refresh

          </button>

        </div>


        <div className="table-wrapper">

          <table className="jobs-table">

            <thead>

              <tr>
                <th>Pipeline</th>
                <th>Environment</th>
                <th>Version</th>
                <th>Status</th>
                <th>Created</th>
                <th>Logs</th>
              </tr>

            </thead>

            <tbody>

              {jobs.map((job) => (

                <tr key={job.id}>

                  <td>{job.name}</td>

                  <td>{job.environment}</td>

                  <td>
                    {String(
                      job.parameters.version || "-"
                    )}
                  </td>

                  <td>

                    <span
                      className={`job-status ${job.status}`}
                    >
                      {job.status}
                    </span>

                  </td>

                  <td>
                    {new Date(
                      job.created_at
                    ).toLocaleString()}
                  </td>

                  <td>

                    <button
                      className="secondary-button"
                      onClick={() =>
                        setSelectedId(job.id)
                      }
                    >

                      <Terminal size={14} />
                      Logs

                    </button>

                  </td>

                </tr>

              ))}

              {jobs.length === 0 && (

                <tr>

                  <td colSpan={6}>
                    No pipeline executions found.
                  </td>

                </tr>

              )}

            </tbody>

          </table>

        </div>

      </section>


      {selectedJob && (

        <section className="panel">

          <div className="logs-heading">

            <h3>
              Console Output — {selectedJob.name}
            </h3>

            <button
              className="secondary-button"
              onClick={() => setSelectedId(null)}
            >
              Close
            </button>

          </div>

          <pre className="execution-logs">
            {selectedJob.logs ||
              "Waiting for Jenkins output..."}
          </pre>

        </section>

      )}

    </div>

  );

}

