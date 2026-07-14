import { useEffect, useState } from "react";
import { getTodayJobs, applyToJobs, runPipelineNow } from "./api";

/**
 * Per PRD section 5 / 22: this is the ENTIRE UI.
 * One table. Checkboxes. One button. No dashboard, no charts.
 */
export default function App() {
  const [jobs, setJobs] = useState([]);
  const [selected, setSelected] = useState(new Set());
  const [loading, setLoading] = useState(true);
  const [applying, setApplying] = useState(false);

  useEffect(() => {
    getTodayJobs()
      .then(setJobs)
      .catch(() => setJobs([]))
      .finally(() => setLoading(false));
  }, []);

  const toggle = (jobId) => {
    setSelected((prev) => {
      const next = new Set(prev);
      next.has(jobId) ? next.delete(jobId) : next.add(jobId);
      return next;
    });
  };

  const handleApply = async () => {
    setApplying(true);
    try {
      await applyToJobs([...selected]);
      alert(
        "Applications prepared. Each one is paused for your final review " +
          "before actual submission — check the generated/ folder or the " +
          "browser window that opened for each job."
      );
    } catch (e) {
      alert("Something went wrong: " + e.message);
    } finally {
      setApplying(false);
    }
  };

  return (
    <div style={styles.page}>
      <div style={styles.header}>
        <h2 style={styles.title}>Today's Recommended Jobs</h2>
        <button style={styles.refreshBtn} onClick={() => runPipelineNow()}>
          Run search now
        </button>
      </div>

      {loading ? (
        <p>Loading...</p>
      ) : jobs.length === 0 ? (
        <p>No matches above your minimum score yet today.</p>
      ) : (
        <table style={styles.table}>
          <thead>
            <tr>
              <th></th>
              <th>Match</th>
              <th>Position</th>
              <th>Company</th>
              <th>Location</th>
              <th>Job Link</th>
            </tr>
          </thead>
          <tbody>
            {jobs.map((job) => (
              <tr key={job.job_id}>
                <td>
                  <input
                    type="checkbox"
                    checked={selected.has(job.job_id)}
                    onChange={() => toggle(job.job_id)}
                  />
                </td>
                <td>{job.match}%</td>
                <td>{job.position}</td>
                <td>{job.company}</td>
                <td>{job.location}</td>
                <td>
                  <a href={job.job_link} target="_blank" rel="noreferrer">
                    Open Job
                  </a>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}

      <button
        style={styles.applyBtn}
        disabled={selected.size === 0 || applying}
        onClick={handleApply}
      >
        {applying ? "Preparing applications..." : "Apply to Selected Jobs"}
      </button>
    </div>
  );
}

const styles = {
  page: { fontFamily: "sans-serif", maxWidth: 900, margin: "40px auto", padding: "0 16px" },
  header: { display: "flex", justifyContent: "space-between", alignItems: "center" },
  title: { fontWeight: 500 },
  refreshBtn: { padding: "6px 12px" },
  table: { width: "100%", borderCollapse: "collapse", marginTop: 16 },
  applyBtn: { marginTop: 24, padding: "10px 20px", fontSize: 16 },
};
