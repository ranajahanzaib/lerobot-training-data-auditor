import {
  Activity,
  ArrowUpRight,
  Database,
  Download,
  ExternalLink,
  GitBranch,
  LockKeyhole,
  RefreshCw,
  Search,
  ShieldCheck,
} from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { createRoot } from "react-dom/client";
import "./style.css";

type Dataset = {
  rank: number;
  repo_id: string;
  publisher?: string;
  revision: string;
  downloads_30d: number | null;
  hub_license_declaration?: string | null;
  gated: boolean | string;
  files: { path: string; size_bytes: number | null }[];
  card_url: string;
  commercial_eligibility?: string;
  access_status?: string;
  evidence?: {
    url?: string;
    authority?: string;
    title?: string;
    sha256?: string;
  }[];
};

type Snapshot = {
  observed_at: string;
  count: number;
  datasets: Dataset[];
  coverage_note: string;
  source_terms_resolved_count?: number;
  commercially_blocked_count?: number;
  commercial_eligibility_unknown_count?: number;
};

function App() {
  const [data, setData] = useState<Snapshot | null>(null);
  const [query, setQuery] = useState("");
  const [onlyGated, setOnlyGated] = useState(false);
  const [active, setActive] = useState("Overview");
  const [updated, setUpdated] = useState(false);

  useEffect(() => {
    fetch("/top-50.json")
      .then((response) => (response.ok ? response.json() : Promise.reject()))
      .then(setData)
      .catch(() => setData(null));
  }, []);

  const items = useMemo(
    () =>
      data?.datasets.filter(
        (dataset) =>
          (!onlyGated || Boolean(dataset.gated)) &&
          (!query ||
            `${dataset.repo_id} ${dataset.publisher || ""} ${dataset.hub_license_declaration || ""}`
              .toLowerCase()
              .includes(query.toLowerCase())),
      ) || [],
    [data, onlyGated, query],
  );
  const totalFiles =
    data?.datasets.reduce(
      (total, dataset) => total + dataset.files.length,
      0,
    ) || 0;
  const gated =
    data?.datasets.filter((dataset) => Boolean(dataset.gated)).length || 0;
  const refresh = async () => {
    setUpdated(true);
    try {
      const response = await fetch(`/top-50.json?t=${Date.now()}`);
      if (response.ok) setData(await response.json());
    } finally {
      setTimeout(() => setUpdated(false), 1200);
    }
  };

  return (
    <main>
      <aside>
        <div className="brand">
          <div className="logo">
            <Database size={18} />
          </div>
          <span>RobotLedger</span>
        </div>
        <nav>
          <a
            className={active === "Overview" ? "active" : ""}
            href="#overview"
            onClick={() => setActive("Overview")}
          >
            <Activity />
            Overview
          </a>
          <a
            className={active === "Datasets" ? "active" : ""}
            href="#datasets"
            onClick={() => setActive("Datasets")}
          >
            <Search />
            Discover datasets
          </a>
          <a href="#method">
            <GitBranch />
            Evidence method
          </a>
        </nav>
        <div className="aside-note">
          <LockKeyhole size={16} />
          <span>
            Local first
            <br />
            <small>Your signing keys stay with you.</small>
          </span>
        </div>
      </aside>

      <section className="content" id="overview">
        <header>
          <div>
            <div className="eyebrow">DATA GOVERNANCE / OVERVIEW</div>
            <h1>
              Know your training data
              <br />
              <em>before you train.</em>
            </h1>
            <p>
              Evidence-backed licensing and provenance audits for robotics
              datasets.
            </p>
          </div>
          <button onClick={() => (location.href = "#method")}>
            Audit methodology <ArrowUpRight size={15} />
          </button>
        </header>

        <div className="notice">
          <span className="pulse" />
          {data
            ? `Hub snapshot · ${new Date(data.observed_at).toLocaleString()}`
            : "No discovery snapshot available"}
          <span className="notice-sub">
            {data
              ? `${data.commercially_blocked_count ?? 0} restricted by verified source terms · ${data.commercial_eligibility_unknown_count ?? data.count} clearance decisions remain UNKNOWN.`
              : "Run make audit-top50 to discover repositories."}
          </span>
        </div>

        <div className="stats">
          <article>
            <span>DATASETS OBSERVED</span>
            <strong>{data?.count ?? "—"}</strong>
            <small>LeRobot tag, ranked by Hub downloads</small>
          </article>
          <article>
            <span>SOURCE TERMS VERIFIED</span>
            <strong>{data?.source_terms_resolved_count ?? 0}</strong>
            <small>Exact revision-pinned evidence</small>
          </article>
          <article>
            <span>NC BLOCKED</span>
            <strong>{data?.commercially_blocked_count ?? 0}</strong>
            <small>Verified restriction on commercial use</small>
          </article>
          <article>
            <span>UNKNOWN CLEARANCE</span>
            <strong>
              {data?.commercial_eligibility_unknown_count ?? data?.count ?? "—"}
            </strong>
            <small>
              {data
                ? `${gated} gated · ${totalFiles.toLocaleString()} partial file records`
                : "Rights and file coverage remain open"}
            </small>
          </article>
        </div>

        <div className="section-title">
          <div>
            <div className="eyebrow">CURRENT CATALOGUE</div>
            <h2 id="datasets">Top LeRobot repositories</h2>
          </div>
          <button className="refresh" onClick={refresh}>
            <RefreshCw size={14} className={updated ? "spin" : ""} /> Refresh
            snapshot
          </button>
        </div>
        <div className="toolbar">
          <label className="search">
            <Search size={16} />
            <input
              aria-label="Search datasets"
              placeholder="Search repositories, publishers or licence tags"
              value={query}
              onChange={(event) => setQuery(event.target.value)}
            />
          </label>
          <label className="check">
            <input
              type="checkbox"
              checked={onlyGated}
              onChange={(event) => setOnlyGated(event.target.checked)}
            />{" "}
            Gated only
          </label>
          <span className="result-count">
            {items.length} of {data?.count ?? 0}
          </span>
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>RANK</th>
                <th>REPOSITORY</th>
                <th>DOWNLOADS / 30D</th>
                <th>HUB LICENCE TAG</th>
                <th>ACCESS</th>
                <th>FILES OBSERVED (PARTIAL)</th>
                <th>SOURCE EVIDENCE</th>
                <th>POLICY</th>
              </tr>
            </thead>
            <tbody>
              {items.map((dataset) => {
                const sourceEvidence = dataset.evidence?.find(
                  (evidence) => evidence.authority !== "REPOSITORY_METADATA",
                );
                return (
                  <tr key={dataset.repo_id}>
                    <td className="rank">
                      {String(dataset.rank).padStart(2, "0")}
                    </td>
                    <td>
                      <a
                        className="repo"
                        href={dataset.card_url}
                        target="_blank"
                        rel="noreferrer"
                      >
                        {dataset.repo_id}
                        <ExternalLink size={12} />
                      </a>
                      <small className="revision">
                        {dataset.revision?.slice(0, 12) ||
                          "revision unavailable"}
                      </small>
                    </td>
                    <td>{dataset.downloads_30d?.toLocaleString() ?? "—"}</td>
                    <td>
                      <span className="license">
                        {dataset.hub_license_declaration || "undeclared"}
                      </span>
                    </td>
                    <td>
                      {dataset.gated ? (
                        <span className="gated">GATED</span>
                      ) : (
                        <span className="public">PUBLIC</span>
                      )}
                    </td>
                    <td>{dataset.files.length}</td>
                    <td>
                      {sourceEvidence?.url ? (
                        <a
                          className="repo"
                          href={sourceEvidence.url}
                          target="_blank"
                          rel="noreferrer"
                        >
                          Publisher terms
                          <ExternalLink size={12} />
                        </a>
                      ) : (
                        <span className="muted">Not verified</span>
                      )}
                    </td>
                    <td>
                      <span
                        className={
                          dataset.commercial_eligibility === "NC_BLOCKED"
                            ? "blocked"
                            : "unknown"
                        }
                      >
                        {dataset.commercial_eligibility || "UNKNOWN"}
                      </span>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
          {items.length === 0 && (
            <div className="empty">No repositories match these filters.</div>
          )}
        </div>

        <div className="section-title" id="method">
          <div>
            <div className="eyebrow">AUDIT GUARANTEES</div>
            <h2>Evidence before eligibility.</h2>
          </div>
          <span className="tag">CONSERVATIVE POLICY</span>
        </div>
        <div className="cards">
          <article className="feature">
            <div className="icon">
              <ShieldCheck />
            </div>
            <h3>Hub tags are declarations</h3>
            <p>
              Commercial-use decisions require source-issued terms tied to the
              dataset, not merely repository metadata.
            </p>
          </article>
          <article className="feature">
            <div className="icon">
              <GitBranch />
            </div>
            <h3>Lineage is still unresolved</h3>
            <p>
              This snapshot does not claim source relationships or episode-level
              mapping without supporting evidence.
            </p>
          </article>
          <article className="feature">
            <div className="icon">
              <Download />
            </div>
            <h3>Metadata only</h3>
            <p>
              Repository trees were inventoried at immutable revisions. Dataset
              payloads were not downloaded.
            </p>
          </article>
        </div>
        <footer>
          <span>ROBOTLEDGER / OPEN AUDIT INFRASTRUCTURE</span>
          <span>Signatures prove integrity, not legal certification.</span>
        </footer>
      </section>
    </main>
  );
}

createRoot(document.getElementById("root")!).render(<App />);
