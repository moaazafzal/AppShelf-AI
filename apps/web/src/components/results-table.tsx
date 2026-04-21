"use client";

import {
  formatContentType,
  formatStore,
  type ResultRow,
} from "@appshelf/shared";

import { badgeTone, formatDate, formatStaleDays } from "@/lib/format";

type ResultsTableProps = {
  rows: ResultRow[];
  onOpenDetails: (row: ResultRow) => void;
};

export function ResultsTable({ rows, onOpenDetails }: ResultsTableProps) {
  return (
    <div className="table-shell">
      <div className="table-scroll">
        <table className="results-table">
          <thead>
            <tr>
              <th>App Name</th>
              <th>Store</th>
              <th>Content Type</th>
              <th>Genre</th>
              <th>Developer / Seller</th>
              <th>Last Update Date</th>
              <th>Stale For</th>
              <th>Developer Email</th>
              <th>Developer Website</th>
              <th>Developer Phone</th>
              <th>Developer Address</th>
              <th>Store Link</th>
              <th>Contact Source</th>
              <th>Scan Status</th>
            </tr>
          </thead>
          <tbody>
            {rows.length === 0 ? (
              <tr>
                <td colSpan={14}>
                  <div className="empty-state">
                    <strong>No results match the current filters.</strong>
                    <span>Try broadening the date window, store, content type, or search fields.</span>
                  </div>
                </td>
              </tr>
            ) : null}
            {rows.map((row) => (
              <tr key={row.id} onClick={() => onOpenDetails(row)}>
                <td>
                  <div className="app-cell">
                    {row.icon_url ? (
                      // eslint-disable-next-line @next/next/no-img-element
                      <img
                        className="app-icon"
                        src={row.icon_url}
                        alt=""
                        loading="lazy"
                        width={44}
                        height={44}
                      />
                    ) : (
                      <div className="app-icon app-icon-fallback" aria-hidden="true">
                        {row.app_name.slice(0, 1).toUpperCase()}
                      </div>
                    )}
                    <div className="app-cell-copy">
                      <button
                        className="link-button"
                        type="button"
                        onClick={(event) => {
                          event.stopPropagation();
                          onOpenDetails(row);
                        }}
                      >
                        {row.app_name}
                      </button>
                      <span>{row.country?.toUpperCase() ?? "Global storefront"}</span>
                    </div>
                  </div>
                </td>
                <td>
                  <span className="badge">{formatStore(row.store)}</span>
                </td>
                <td>
                  <span className="badge badge-soft">{formatContentType(row.content_type)}</span>
                </td>
                <td>{row.genre ?? "Unknown"}</td>
                <td>{row.developer_name ?? "Unknown"}</td>
                <td>{formatDate(row.last_update_date)}</td>
                <td>{formatStaleDays(row.stale_days)}</td>
                <td>{row.support_email ?? "Not publicly listed"}</td>
                <td>
                  {row.developer_website ? (
                    <a
                      href={row.developer_website}
                      target="_blank"
                      rel="noreferrer"
                      onClick={(event) => event.stopPropagation()}
                    >
                      Website
                    </a>
                  ) : (
                    "Not publicly listed"
                  )}
                </td>
                <td>{row.developer_phone_display}</td>
                <td>{row.developer_address ?? "Not publicly listed"}</td>
                <td>
                  {row.store_url ? (
                    <a
                      href={row.store_url}
                      target="_blank"
                      rel="noreferrer"
                      onClick={(event) => event.stopPropagation()}
                    >
                      Open listing
                    </a>
                  ) : (
                    "Unavailable"
                  )}
                </td>
                <td>{row.contact_source}</td>
                <td>
                  <span className={`badge badge-${badgeTone(row.scan_status)}`}>{row.scan_status}</span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
