
import { useRef, useState } from "react";

import type { FormEvent } from "react";

import {
  Play,
  Loader2,
  ShieldCheck,
  CheckCircle2,
  AlertCircle,
} from "lucide-react";

import { createTerraformJob } from "../services/api";

import type { Job } from "../types/job";

import type {
  TerraformJobCreate,
} from "../types/approval";


interface TerraformPlanFormProps {
  onCreated: (job: Job) => void;
}


export default function TerraformPlanForm({
  onCreated,
}: TerraformPlanFormProps) {

  const [name, setName] = useState("");

  const [submitting, setSubmitting] = useState(false);

  const [error, setError] = useState("");

  const [success, setSuccess] = useState("");

  const submissionLock = useRef(false);


  // ========================================
  // Submit Terraform Plan
  // ========================================

  async function handleSubmit(
    event: FormEvent<HTMLFormElement>,
  ) {

    event.preventDefault();

    if (submissionLock.current) {
      return;
    }

    setError("");
    setSuccess("");

    const requestName = name.trim();


    // Validate request name

    if (!requestName) {

      setError("Request name is required.");

      return;

    }

    if (requestName.length > 200) {

      setError(
        "Request name must not exceed 200 characters.",
      );

      return;

    }


    // Build validated request payload

    const payload: TerraformJobCreate = {

      name: requestName,

      job_type: "terraform",

      environment: "dev",

      parameters: {

        action: "plan",

        template: "local-sandbox",

      },

    };


    submissionLock.current = true;

    setSubmitting(true);

    let createdJob: Job;


    try {

      createdJob = await createTerraformJob(payload);

    } catch (err) {

      setError(
        err instanceof Error
          ? err.message
          : "Unable to submit Terraform request.",
      );

      return;

    } finally {

      submissionLock.current = false;

      setSubmitting(false);

    }


    setSuccess(
      `Terraform plan request "${createdJob.name}" submitted successfully.`,
    );

    setName("");

    onCreated(createdJob);

  }


  // ========================================
  // Render Form
  // ========================================

  return (

    <section className="panel terraform-form-panel">

      <div className="terraform-form-heading">

        <h2>Request Infrastructure</h2>

        <p className="subtitle">

          Generate a Terraform plan for the
          development sandbox.

        </p>

      </div>


      <form
        className="job-form terraform-plan-form"
        onSubmit={handleSubmit}
      >

        {/* Request Name */}

        <label className="terraform-full-width">

          Request Name

          <input

            type="text"

            placeholder="Development Infrastructure Test"

            value={name}

            onChange={(event) =>
              setName(event.target.value)
            }

            maxLength={200}

            required

            disabled={submitting}

          />

          <span className="terraform-field-hint">

            {name.length}/200 characters

          </span>

        </label>


        {/* Environment */}

        <label>

          Environment

          <select
            value="dev"
            disabled
          >

            <option value="dev">

              Development (dev)

            </option>

          </select>

        </label>


        {/* Infrastructure Template */}

        <label>

          Infrastructure Template

          <select
            value="local-sandbox"
            disabled
          >

            <option value="local-sandbox">

              Local Sandbox

            </option>

          </select>

        </label>


        {/* Terraform Action */}

        <label className="terraform-full-width">

          Terraform Action

          <input

            type="text"

            value="Plan"

            readOnly

          />

        </label>


        {/* Security Notice */}

        <div className="terraform-form-notice terraform-full-width">

          <ShieldCheck size={20} />

          <p>

            This request generates a local Terraform
            plan only. AWS provisioning, apply and
            destroy operations are disabled.

          </p>

        </div>


        {/* Error Message */}

        {error && (

          <div
            className="error-message terraform-full-width"
            role="alert"
          >

            <AlertCircle size={18} />

            {error}

          </div>

        )}


        {/* Success Message */}

        {success && (

          <div
            className="terraform-success-message terraform-full-width"
            role="status"
          >

            <CheckCircle2 size={18} />

            {success}

          </div>

        )}


        {/* Submit Button */}

        <button

          type="submit"

          className="primary-button terraform-submit-button terraform-full-width"

          disabled={
            submitting || !name.trim()
          }

        >

          {submitting ? (

            <>

              <Loader2
                size={18}
                className="terraform-spinner"
              />

              Submitting Request...

            </>

          ) : (

            <>

              <Play size={18} />

              Generate Terraform Plan

            </>

          )}

        </button>

      </form>

    </section>

  );

}

