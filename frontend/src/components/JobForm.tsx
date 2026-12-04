
import { useState, type FormEvent } from "react";
import { createJob } from "../services/api";
import type { Environment, JobType } from "../types/job";

interface Props {
  onCreated: () => void;
}

export default function JobForm({ onCreated }: Props) {
  const [name, setName] = useState("");
  const [jobType, setJobType] = useState<JobType>("pipeline");
  const [environment, setEnvironment] =
    useState<Environment>("dev");

  const [application, setApplication] = useState("nginx");
  const [version, setVersion] = useState("1.0.0");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();

    setLoading(true);
    setError("");

    try {
      await createJob({
        name,
        job_type: jobType,
        environment,
        parameters: {
          application,
          version,
        },
      });

      setName("");
      onCreated();

    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Submission failed"
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <section className="panel">
      <h3>Create Execution Job</h3>

      <p className="subtitle">
        Submit a background execution request.
        Currently runs in simulation mode.
      </p>

      <form className="job-form" onSubmit={handleSubmit}>
        <label>
          Job Name
          <input
            required
            maxLength={200}
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="Deploy Nginx Application"
          />
        </label>

        <label>
          Job Type
          <select
            value={jobType}
            onChange={(e) =>
              setJobType(e.target.value as JobType)
            }
          >
            <option value="pipeline">Pipeline</option>
            <option value="terraform">Terraform</option>
            <option value="ansible">Ansible</option>
            <option value="kubernetes">Kubernetes</option>
          </select>
        </label>

        <label>
          Environment
          <select
            value={environment}
            onChange={(e) =>
              setEnvironment(e.target.value as Environment)
            }
          >
            <option value="dev">Development</option>
            <option value="qa">QA</option>
          </select>
        </label>

        <label>
          Application
          <input
            required
            value={application}
            onChange={(e) => setApplication(e.target.value)}
          />
        </label>

        <label>
          Application Version
          <input
            required
            value={version}
            onChange={(e) => setVersion(e.target.value)}
          />
        </label>

        {error && (
          <div className="error-message">{error}</div>
        )}

        <button
          className="primary-button"
          type="submit"
          disabled={loading}
        >
          {loading ? "Submitting..." : "Execute Job"}
        </button>
      </form>
    </section>
  );
}

