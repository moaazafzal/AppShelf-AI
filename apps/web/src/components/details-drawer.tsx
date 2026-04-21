"use client";

import { formatContentType, formatStore, type ResultDetails } from "@appshelf/shared";

import { formatDate, formatDateTime, formatStaleDays } from "@/lib/format";

type DetailsDrawerProps = {
  details: ResultDetails | null;
  isOpen: boolean;
  isLoading: boolean;
  onClose: () => void;
  onRescan: () => void;
  isRescanning: boolean;
};

export function DetailsDrawer({
  details,
  isOpen,
  isLoading,
  onClose,
  onRescan,
  isRescanning,
}: DetailsDrawerProps) {
  return (
    <div className={`drawer-backdrop ${isOpen ? "is-open" : ""}`} onClick={onClose}>
      <aside className={`drawer ${isOpen ? "is-open" : ""}`} onClick={(event) => event.stopPropagation()}>
        <div className="drawer-header">
          <div>
            <p className="eyebrow">App detail</p>
            <h2>{details?.app_name ?? "Loading app detail"}</h2>
          </div>
          <button className="ghost-button" type="button" onClick={onClose}>
            Close
          </button>
        </div>

        {isLoading || !details ? (
          <div className="drawer-loading">Loading detail view…</div>
        ) : (
          <>
            <div className="drawer-hero">
              {details.icon_url ? (
                // eslint-disable-next-line @next/next/no-img-element
                <img className="drawer-icon" src={details.icon_url} alt="" width={72} height={72} />
              ) : (
                <div className="drawer-icon drawer-icon-fallback" aria-hidden="true">
                  {details.app_name.slice(0, 1).toUpperCase()}
                </div>
              )}
              <div>
                <p className="eyebrow">Public listing snapshot</p>
                <h3>{details.app_name}</h3>
                <p className="drawer-meta">
                  {formatStore(details.store)} · {details.country?.toUpperCase() ?? "Global"} ·{" "}
                  {formatContentType(details.content_type)}
                </p>
              </div>
            </div>

            <div className="drawer-grid">
              <div className="metric-card">
                <span>Store</span>
                <strong>{formatStore(details.store)}</strong>
              </div>
              <div className="metric-card">
                <span>Content type</span>
                <strong>{formatContentType(details.content_type)}</strong>
              </div>
              <div className="metric-card">
                <span>Last updated</span>
                <strong>{formatDate(details.last_update_date)}</strong>
              </div>
              <div className="metric-card">
                <span>Stale for</span>
                <strong>{formatStaleDays(details.stale_days)}</strong>
              </div>
            </div>

            <div className="detail-section">
              <div className="detail-row">
                <span>Developer / Seller</span>
                <strong>{details.developer_name ?? "Unknown"}</strong>
              </div>
              <div className="detail-row">
                <span>Genre</span>
                <strong>{details.genre ?? "Unknown"}</strong>
              </div>
              <div className="detail-row">
                <span>Email</span>
                <strong>{details.support_email ?? "Not publicly listed"}</strong>
              </div>
              <div className="detail-row">
                <span>Phone</span>
                <strong>{details.developer_phone_display}</strong>
              </div>
              <div className="detail-row">
                <span>Developer website</span>
                <strong>
                  {details.developer_website ? (
                    <a href={details.developer_website} target="_blank" rel="noreferrer">
                      {details.developer_website}
                    </a>
                  ) : (
                    "Not publicly listed"
                  )}
                </strong>
              </div>
              <div className="detail-row">
                <span>Support URL</span>
                <strong>
                  {details.support_url ? (
                    <a href={details.support_url} target="_blank" rel="noreferrer">
                      {details.support_url}
                    </a>
                  ) : (
                    "Not publicly listed"
                  )}
                </strong>
              </div>
              <div className="detail-row">
                <span>Privacy URL</span>
                <strong>
                  {details.privacy_url ? (
                    <a href={details.privacy_url} target="_blank" rel="noreferrer">
                      {details.privacy_url}
                    </a>
                  ) : (
                    "Not publicly listed"
                  )}
                </strong>
              </div>
              <div className="detail-row">
                <span>Contact source</span>
                <strong>{details.contact_source}</strong>
              </div>
              <div className="detail-row">
                <span>Developer address</span>
                <strong>{details.developer_address ?? "Not publicly listed"}</strong>
              </div>
              <div className="detail-row">
                <span>Last scanned</span>
                <strong>{formatDateTime(details.last_scanned_at)}</strong>
              </div>
            </div>

            <div className="detail-actions">
              <button className="primary-button" type="button" onClick={onRescan} disabled={isRescanning}>
                {isRescanning ? "Queueing rescan…" : "Queue rescan"}
              </button>
              {details.store_url ? (
                <a className="ghost-button" href={details.store_url} target="_blank" rel="noreferrer">
                  Open store page
                </a>
              ) : null}
            </div>

            <div className="detail-section">
              <div className="section-heading">
                <h3>Scan history</h3>
                <p>Latest scan runs and snapshot references.</p>
              </div>
              <div className="scan-history">
                {details.scans.length === 0 ? (
                  <p>No scans recorded yet.</p>
                ) : (
                  details.scans.map((scan) => (
                    <article key={scan.id} className="scan-card">
                      <div>
                        <strong>{scan.status}</strong>
                        <span>{scan.source_type}</span>
                      </div>
                      <span>{formatDateTime(scan.scanned_at)}</span>
                      {scan.error_message ? <p>{scan.error_message}</p> : null}
                      {scan.raw_snapshot_path ? <code>{scan.raw_snapshot_path}</code> : null}
                    </article>
                  ))
                )}
              </div>
            </div>
          </>
        )}
      </aside>
    </div>
  );
}
