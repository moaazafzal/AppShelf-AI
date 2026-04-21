"use client";

import {
  buildDateFilterSummary,
  COMPARISON_MODE_OPTIONS,
  CONTENT_TYPE_OPTIONS,
  DEFAULT_FILTERS,
  MONTH_OPTIONS,
  QUICK_PRESETS,
  SORT_OPTIONS,
  STORE_OPTIONS,
  type DashboardFilters,
  type FiltersOptionsResponse,
  type ResultDetails,
  type ResultRow,
  filtersToSearchParams,
} from "@appshelf/shared";
import { startTransition, useDeferredValue, useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";

import {
  buildExportUrl,
  fetchFilterOptions,
  fetchResultDetails,
  fetchResults,
  seedDemoData,
  queueRescan,
  queueScan,
} from "@/lib/api";
import { ResultsTable } from "@/components/results-table";
import { DetailsDrawer } from "@/components/details-drawer";

const SAVED_PRESETS_KEY = "appshelf-ai.saved-presets";

type SavedPreset = {
  id: string;
  name: string;
  filters: DashboardFilters;
};

type DashboardProps = {
  initialFilters: DashboardFilters;
};

type ScanFormState = {
  search_term: string;
  category: string;
  country: string;
  limit: string;
};

const EMPTY_OPTIONS: FiltersOptionsResponse = {
  developers: [],
  genres: [],
  countries: [],
  years: [],
};

const INITIAL_SCAN_FORM: ScanFormState = {
  search_term: "puzzle",
  category: "",
  country: "us",
  limit: "25",
};

export function Dashboard({ initialFilters }: DashboardProps) {
  const router = useRouter();
  const [filters, setFilters] = useState<DashboardFilters>(initialFilters);
  const [options, setOptions] = useState<FiltersOptionsResponse>(EMPTY_OPTIONS);
  const [rows, setRows] = useState<ResultRow[]>([]);
  const [total, setTotal] = useState(0);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedRow, setSelectedRow] = useState<ResultRow | null>(null);
  const [selectedDetails, setSelectedDetails] = useState<ResultDetails | null>(null);
  const [isDetailsLoading, setIsDetailsLoading] = useState(false);
  const [isRescanning, setIsRescanning] = useState(false);
  const [scanForm, setScanForm] = useState<ScanFormState>(INITIAL_SCAN_FORM);
  const [scanMessage, setScanMessage] = useState<string | null>(null);
  const [scanError, setScanError] = useState<string | null>(null);
  const [isQueueingScan, setIsQueueingScan] = useState(false);
  const [isSeedingDemo, setIsSeedingDemo] = useState(false);
  const [presetName, setPresetName] = useState("");
  const [shareMessage, setShareMessage] = useState<string | null>(null);
  const [savedPresets, setSavedPresets] = useState<SavedPreset[]>(() => {
    if (typeof window === "undefined") {
      return [];
    }

    try {
      const raw = localStorage.getItem(SAVED_PRESETS_KEY);
      return raw ? (JSON.parse(raw) as SavedPreset[]) : [];
    } catch {
      return [];
    }
  });

  const deferredAppName = useDeferredValue(filters.app_name);
  const deferredDeveloperName = useDeferredValue(filters.developer_name);
  const requestFilters = useMemo(
    () => ({
      ...filters,
      app_name: deferredAppName,
      developer_name: deferredDeveloperName,
    }),
    [deferredAppName, deferredDeveloperName, filters],
  );

  useEffect(() => {
    fetchFilterOptions()
      .then((payload) => {
        setOptions(payload);
      })
      .catch(() => {
        setOptions(EMPTY_OPTIONS);
      });
  }, []);

  useEffect(() => {
    const controller = new AbortController();

    fetchResults(requestFilters)
      .then((payload) => {
        if (controller.signal.aborted) {
          return;
        }
        setRows(payload.items);
        setTotal(payload.total);
      })
      .catch((cause: unknown) => {
        if (controller.signal.aborted) {
          return;
        }
        setError(cause instanceof Error ? cause.message : "Failed to load results.");
      })
      .finally(() => {
        if (!controller.signal.aborted) {
          setIsLoading(false);
        }
      });

    return () => controller.abort();
  }, [requestFilters]);

  useEffect(() => {
    const params = filtersToSearchParams(filters).toString();
    startTransition(() => {
      router.replace(params ? `/?${params}` : "/", { scroll: false });
    });
  }, [filters, router]);

  useEffect(() => {
    if (!selectedRow) {
      return;
    }

    fetchResultDetails(selectedRow.id)
      .then((payload) => {
        setSelectedDetails(payload);
      })
      .catch(() => {
        setSelectedDetails(null);
      })
      .finally(() => {
        setIsDetailsLoading(false);
      });
  }, [selectedRow]);

  function updateFilters(partial: Partial<DashboardFilters>, options?: { resetPage?: boolean }) {
    setIsLoading(true);
    setError(null);
    setFilters((current) => ({
      ...current,
      ...partial,
      page: options?.resetPage === false ? current.page : "1",
    }));
  }

  function clearFilters() {
    setIsLoading(true);
    setError(null);
    setFilters(DEFAULT_FILTERS);
  }

  function applyPreset(nextFilters: Partial<DashboardFilters>) {
    setIsLoading(true);
    setError(null);
    setFilters((current) => ({
      ...current,
      ...DEFAULT_FILTERS,
      ...nextFilters,
      page: "1",
    }));
  }

  function savePreset() {
    const trimmed = presetName.trim();
    if (!trimmed) {
      return;
    }

    const preset: SavedPreset = {
      id: `${Date.now()}`,
      name: trimmed,
      filters,
    };
    const nextPresets = [preset, ...savedPresets].slice(0, 8);
    setSavedPresets(nextPresets);
    localStorage.setItem(SAVED_PRESETS_KEY, JSON.stringify(nextPresets));
    setPresetName("");
  }

  async function submitScan() {
    setIsQueueingScan(true);
    setScanError(null);
    setScanMessage(null);

    try {
      const result = await queueScan({
        store: filters.store,
        content_type: filters.content_type,
        search_term: scanForm.search_term || undefined,
        category: scanForm.category || undefined,
        country: scanForm.country || undefined,
        limit: Number(scanForm.limit) || 25,
      });
      setScanMessage(result.message);
    } catch (cause) {
      setScanError(cause instanceof Error ? cause.message : "Failed to queue scan.");
    } finally {
      setIsQueueingScan(false);
    }
  }

  async function handleRescan() {
    if (!selectedRow) {
      return;
    }
    setIsRescanning(true);
    try {
      await queueRescan(selectedRow.id);
      setScanMessage("Rescan queued for the selected app.");
    } catch (cause) {
      setScanError(cause instanceof Error ? cause.message : "Failed to queue rescan.");
    } finally {
      setIsRescanning(false);
    }
  }

  const totalPages = Math.max(Math.ceil(total / Number(filters.page_size || "25")), 1);
  const dateSummary = buildDateFilterSummary(filters);
  const dateModeIsRange = filters.comparison_mode === "between";
  const dateModeUsesSingleDate = filters.comparison_mode !== "between";
  const exactDateActive = Boolean(filters.exact_date);
  const activeFilterPills = [
    filters.store !== DEFAULT_FILTERS.store ? `Store: ${filters.store}` : null,
    filters.content_type !== DEFAULT_FILTERS.content_type ? `Type: ${filters.content_type}` : null,
    filters.country ? `Country: ${filters.country.toUpperCase()}` : null,
    filters.genre ? `Genre: ${filters.genre}` : null,
    filters.app_name ? `App: ${filters.app_name}` : null,
    filters.developer_name ? `Developer: ${filters.developer_name}` : null,
    dateSummary !== "No date filter" ? `Date: ${dateSummary}` : null,
  ].filter(Boolean) as string[];

  function updateSort(nextSortBy: DashboardFilters["sort_by"]) {
    const nextSortOrder =
      nextSortBy === "newest_update"
        ? "desc"
        : nextSortBy === "oldest_update"
          ? "asc"
          : filters.sort_order;

    updateFilters({ sort_by: nextSortBy, sort_order: nextSortOrder });
  }

  function deletePreset(presetId: string) {
    const nextPresets = savedPresets.filter((preset) => preset.id !== presetId);
    setSavedPresets(nextPresets);
    localStorage.setItem(SAVED_PRESETS_KEY, JSON.stringify(nextPresets));
  }

  async function copyShareLink() {
    const nextUrl =
      typeof window === "undefined"
        ? ""
        : `${window.location.origin}/?${filtersToSearchParams(filters).toString()}`;

    try {
      await navigator.clipboard.writeText(nextUrl);
      setShareMessage("Shareable link copied.");
      window.setTimeout(() => setShareMessage(null), 1800);
    } catch {
      setShareMessage("Unable to copy link on this browser.");
      window.setTimeout(() => setShareMessage(null), 1800);
    }
  }

  async function loadDemoData() {
    setIsSeedingDemo(true);
    setScanError(null);
    setScanMessage(null);

    try {
      const result = await seedDemoData();
      setScanMessage(result.message);
      setIsLoading(true);
      const refreshed = await fetchResults(requestFilters);
      setRows(refreshed.items);
      setTotal(refreshed.total);
    } catch (cause) {
      setScanError(cause instanceof Error ? cause.message : "Failed to load demo data.");
    } finally {
      setIsLoading(false);
      setIsSeedingDemo(false);
    }
  }

  return (
    <>
      <main className="dashboard-shell">
        <section className="hero-card">
          <div className="hero-copy">
            <p className="eyebrow">Store intelligence dashboard</p>
            <h1>Discover mobile apps and games that have gone stale on Google Play and the App Store.</h1>
            <p className="hero-text">
              Filter by year, month, day, exact date, or range. Switch between apps, games, or both,
              preserve queries in the URL, export the current result set, and queue fresh scans from
              public store pages.
            </p>
          </div>
          <div className="hero-stat-grid">
            <article className="stat-card">
              <span>Active result set</span>
              <strong>{total.toLocaleString()}</strong>
              <p>Rows matching the current filters.</p>
            </article>
            <article className="stat-card">
              <span>Date logic</span>
              <strong>{dateSummary}</strong>
              <p>Driven by generic year, month, day, exact-date, and range controls.</p>
            </article>
            <article className="stat-card">
              <span>Content scope</span>
              <strong>{filters.content_type}</strong>
              <p>Apps only, games only, or both.</p>
            </article>
          </div>
        </section>

        <section className="layout-grid">
          <div className="panel filter-panel">
            <div className="section-heading">
              <h2>Filters</h2>
              <p>Generic month, year, day, exact-date, and range filtering with URL persistence.</p>
            </div>

            <div className="toolbar-row">
              <button className="ghost-button" type="button" onClick={copyShareLink}>
                Copy share link
              </button>
              {shareMessage ? <span className="toolbar-message">{shareMessage}</span> : null}
            </div>

            {activeFilterPills.length > 0 ? (
              <div className="active-filter-strip">
                {activeFilterPills.map((pill) => (
                  <span key={pill} className="badge badge-soft">
                    {pill}
                  </span>
                ))}
              </div>
            ) : null}

            <div className="preset-strip">
              {QUICK_PRESETS.map((preset) => (
                <button
                  key={preset.key}
                  className="chip"
                  type="button"
                  onClick={() => applyPreset(preset.filters)}
                >
                  {preset.label}
                </button>
              ))}
            </div>

            <div className="field-grid">
              <label>
                <span>Store</span>
                <select value={filters.store} onChange={(event) => updateFilters({ store: event.target.value as DashboardFilters["store"] })}>
                  {STORE_OPTIONS.map((option) => (
                    <option key={option.value} value={option.value}>
                      {option.label}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                <span>Content type</span>
                <select
                  value={filters.content_type}
                  onChange={(event) =>
                    updateFilters({ content_type: event.target.value as DashboardFilters["content_type"] })
                  }
                >
                  {CONTENT_TYPE_OPTIONS.map((option) => (
                    <option key={option.value} value={option.value}>
                      {option.label}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                <span>Comparison mode</span>
                <select
                  value={filters.comparison_mode}
                  onChange={(event) =>
                    updateFilters({
                      comparison_mode: event.target.value as DashboardFilters["comparison_mode"],
                    })
                  }
                >
                  {COMPARISON_MODE_OPTIONS.map((option) => (
                    <option key={option.value} value={option.value}>
                      {option.label}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                <span>Country / storefront</span>
                <input
                  placeholder="All storefronts"
                  value={filters.country}
                  list="country-options"
                  onChange={(event) => updateFilters({ country: event.target.value.toLowerCase() })}
                />
              </label>
            </div>

            <div className="section-heading compact">
              <h3>Date controls</h3>
              <p>
                If exact date is set, it overrides the year/month/day inputs. Range mode uses start and end dates.
              </p>
            </div>

            <div className="field-grid">
              <label>
                <span>Year</span>
                <input
                  inputMode="numeric"
                  placeholder="2024"
                  list="year-options"
                  value={filters.year}
                  disabled={!dateModeUsesSingleDate || exactDateActive}
                  onChange={(event) => updateFilters({ year: event.target.value, exact_date: "" })}
                />
              </label>
              <label>
                <span>Month</span>
                <select
                  value={filters.month}
                  disabled={!dateModeUsesSingleDate || exactDateActive}
                  onChange={(event) => updateFilters({ month: event.target.value, exact_date: "" })}
                >
                  <option value="">Any month</option>
                  {MONTH_OPTIONS.map((option) => (
                    <option key={option.value} value={option.value}>
                      {option.label}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                <span>Day</span>
                <input
                  inputMode="numeric"
                  placeholder="15"
                  value={filters.day}
                  disabled={!dateModeUsesSingleDate || exactDateActive}
                  onChange={(event) => updateFilters({ day: event.target.value, exact_date: "" })}
                />
              </label>
              <label>
                <span>Exact date</span>
                <input
                  type="date"
                  disabled={!dateModeUsesSingleDate}
                  value={filters.exact_date}
                  onChange={(event) =>
                    updateFilters({
                      exact_date: event.target.value,
                      year: "",
                      month: "",
                      day: "",
                    })
                  }
                />
              </label>
              <label>
                <span>Start date</span>
                <input
                  type="date"
                  disabled={!dateModeIsRange}
                  value={filters.start_date}
                  onChange={(event) => updateFilters({ start_date: event.target.value })}
                />
              </label>
              <label>
                <span>End date</span>
                <input
                  type="date"
                  disabled={!dateModeIsRange}
                  value={filters.end_date}
                  onChange={(event) => updateFilters({ end_date: event.target.value })}
                />
              </label>
            </div>

            <p className="control-helper">
              Current interpretation: <strong>{dateSummary}</strong>
            </p>

            <div className="field-grid">
              <label>
                <span>App name</span>
                <input
                  value={filters.app_name}
                  placeholder="Search app title"
                  onChange={(event) => updateFilters({ app_name: event.target.value })}
                />
              </label>
              <label>
                <span>Developer</span>
                <input
                  list="developer-options"
                  value={filters.developer_name}
                  placeholder="Search developer or seller"
                  onChange={(event) => updateFilters({ developer_name: event.target.value })}
                />
              </label>
              <label>
                <span>Genre / category</span>
                <input
                  list="genre-options"
                  value={filters.genre}
                  placeholder="Puzzle, Finance, Utilities"
                  onChange={(event) => updateFilters({ genre: event.target.value })}
                />
              </label>
              <label>
                <span>Page size</span>
                <select
                  value={filters.page_size}
                  onChange={(event) => updateFilters({ page_size: event.target.value })}
                >
                  <option value="25">25 rows</option>
                  <option value="50">50 rows</option>
                  <option value="100">100 rows</option>
                </select>
              </label>
              <label>
                <span>Sort by</span>
                <select
                  value={filters.sort_by}
                  onChange={(event) => updateSort(event.target.value as DashboardFilters["sort_by"])}
                >
                  {SORT_OPTIONS.map((option) => (
                    <option key={option.value} value={option.value}>
                      {option.label}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                <span>Sort order</span>
                <select
                  value={filters.sort_order}
                  onChange={(event) =>
                    updateFilters({ sort_order: event.target.value as DashboardFilters["sort_order"] })
                  }
                >
                  <option value="asc">Ascending</option>
                  <option value="desc">Descending</option>
                </select>
              </label>
            </div>

            <div className="action-row">
              <button className="primary-button" type="button" onClick={clearFilters}>
                Clear filters
              </button>
              <a className="ghost-button" href={buildExportUrl("csv", filters)} target="_blank" rel="noreferrer">
                Export CSV
              </a>
              <a className="ghost-button" href={buildExportUrl("json", filters)} target="_blank" rel="noreferrer">
                Export JSON
              </a>
            </div>

            <div className="saved-presets">
              <div className="preset-row">
                <input
                  value={presetName}
                  placeholder="Save current filter preset"
                  onChange={(event) => setPresetName(event.target.value)}
                />
                <button className="ghost-button" type="button" onClick={savePreset}>
                  Save preset
                </button>
              </div>
              <div className="preset-strip">
                {savedPresets.map((preset) => (
                  <div key={preset.id} className="preset-chip-group">
                    <button
                      className="chip chip-secondary"
                      type="button"
                      onClick={() => {
                        setIsLoading(true);
                        setError(null);
                        setFilters(preset.filters);
                      }}
                    >
                      {preset.name}
                    </button>
                    <button
                      className="chip chip-delete"
                      type="button"
                      aria-label={`Delete ${preset.name}`}
                      onClick={() => deletePreset(preset.id)}
                    >
                      ×
                    </button>
                  </div>
                ))}
              </div>
            </div>

            <p className="disclaimer">
              Public-data only. Contact details may be missing, incomplete, or unavailable on a listing or linked
              support site.
            </p>
          </div>

          <div className="panel scan-panel">
            <div className="section-heading">
              <h2>Queue a scan</h2>
              <p>
                Target a public search term or category and ingest fresh store pages. If Redis or the worker is not
                available, the API falls back to background mode automatically.
              </p>
            </div>
            <div className="field-grid">
              <label>
                <span>Search term</span>
                <input
                  value={scanForm.search_term}
                  onChange={(event) => setScanForm((current) => ({ ...current, search_term: event.target.value }))}
                />
              </label>
              <label>
                <span>Category keyword</span>
                <input
                  value={scanForm.category}
                  onChange={(event) => setScanForm((current) => ({ ...current, category: event.target.value }))}
                />
              </label>
              <label>
                <span>Country</span>
                <input
                  value={scanForm.country}
                  onChange={(event) => setScanForm((current) => ({ ...current, country: event.target.value.toLowerCase() }))}
                />
              </label>
              <label>
                <span>Limit</span>
                <input
                  inputMode="numeric"
                  value={scanForm.limit}
                  onChange={(event) => setScanForm((current) => ({ ...current, limit: event.target.value }))}
                />
              </label>
            </div>
            <div className="action-row">
              <button className="primary-button" type="button" onClick={submitScan} disabled={isQueueingScan}>
                {isQueueingScan ? "Queueing scan…" : "Queue scan"}
              </button>
              <button className="ghost-button" type="button" onClick={loadDemoData} disabled={isSeedingDemo}>
                {isSeedingDemo ? "Loading demo…" : "Load demo data"}
              </button>
            </div>
            {scanMessage ? <p className="inline-notice success">{scanMessage}</p> : null}
            {scanError ? <p className="inline-notice danger">{scanError}</p> : null}
          </div>
        </section>

        <section className="panel results-panel">
          <div className="results-toolbar">
            <div>
              <p className="eyebrow">Results</p>
              <h2>Matching apps and games</h2>
              <p>
                {total.toLocaleString()} matches for the current filters. The table supports apps, games, or both,
                with dynamic store/date filtering and contact source tracking.
              </p>
            </div>
            <div className="pagination-controls">
              <button
                className="ghost-button"
                type="button"
                disabled={Number(filters.page) <= 1}
                onClick={() => updateFilters({ page: `${Math.max(Number(filters.page) - 1, 1)}` }, { resetPage: false })}
              >
                Previous
              </button>
              <span>
                Page {filters.page} / {totalPages}
              </span>
              <button
                className="ghost-button"
                type="button"
                disabled={Number(filters.page) >= totalPages}
                onClick={() =>
                  updateFilters(
                    { page: `${Math.min(Number(filters.page) + 1, totalPages)}` },
                    { resetPage: false },
                  )
                }
              >
                Next
              </button>
            </div>
          </div>

          {error ? <div className="inline-notice danger">{error}</div> : null}
          {isLoading ? <div className="loading-panel">Refreshing results…</div> : null}
          {!isLoading && rows.length === 0 ? (
            <div className="empty-actions">
              <button className="ghost-button" type="button" onClick={loadDemoData} disabled={isSeedingDemo}>
                {isSeedingDemo ? "Loading demo…" : "Load demo data"}
              </button>
              <button className="ghost-button" type="button" onClick={submitScan} disabled={isQueueingScan}>
                {isQueueingScan ? "Queueing scan…" : "Queue a starter scan"}
              </button>
            </div>
          ) : null}
          <ResultsTable
            rows={rows}
            onOpenDetails={(row) => {
              setIsDetailsLoading(true);
              setSelectedDetails(null);
              setSelectedRow(row);
            }}
          />
        </section>
      </main>

      <datalist id="developer-options">
        {options.developers.map((developer) => (
          <option key={developer} value={developer} />
        ))}
      </datalist>

      <datalist id="genre-options">
        {options.genres.map((genre) => (
          <option key={genre} value={genre} />
        ))}
      </datalist>

      <datalist id="country-options">
        {options.countries.map((country) => (
          <option key={country} value={country} />
        ))}
      </datalist>

      <datalist id="year-options">
        {options.years.map((year) => (
          <option key={year} value={year} />
        ))}
      </datalist>

      <DetailsDrawer
        details={selectedDetails}
        isOpen={Boolean(selectedRow)}
        isLoading={isDetailsLoading}
        onClose={() => {
          setIsDetailsLoading(false);
          setSelectedDetails(null);
          setSelectedRow(null);
        }}
        onRescan={handleRescan}
        isRescanning={isRescanning}
      />
    </>
  );
}
