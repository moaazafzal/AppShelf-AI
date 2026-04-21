import {
  type DashboardFilters,
  type DemoSeedResponse,
  type FiltersOptionsResponse,
  type ResultDetails,
  type ResultsResponse,
  type ScanRequest,
  filtersToSearchParams,
} from "@appshelf/shared";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

function buildApiUrl(path: string, params?: URLSearchParams) {
  const url = new URL(path, API_BASE_URL.endsWith("/") ? API_BASE_URL : `${API_BASE_URL}/`);
  if (params) {
    url.search = params.toString();
  }
  return url.toString();
}

export async function fetchResults(filters: DashboardFilters): Promise<ResultsResponse> {
  const response = await fetch(buildApiUrl("/results", filtersToSearchParams(filters)), {
    cache: "no-store",
  });

  if (!response.ok) {
    throw new Error(`Failed to load results (${response.status})`);
  }

  return response.json();
}

export async function fetchFilterOptions(): Promise<FiltersOptionsResponse> {
  const response = await fetch(buildApiUrl("/filters/options"), { cache: "no-store" });
  if (!response.ok) {
    throw new Error(`Failed to load filter options (${response.status})`);
  }
  return response.json();
}

export async function fetchResultDetails(appId: number): Promise<ResultDetails> {
  const response = await fetch(buildApiUrl(`/results/${appId}`), { cache: "no-store" });
  if (!response.ok) {
    throw new Error(`Failed to load app details (${response.status})`);
  }
  return response.json();
}

export async function queueScan(payload: ScanRequest) {
  const response = await fetch(buildApiUrl("/scan"), {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    throw new Error(`Failed to queue scan (${response.status})`);
  }

  return response.json();
}

export async function queueRescan(appId: number) {
  const response = await fetch(buildApiUrl(`/rescan/${appId}`), { method: "POST" });
  if (!response.ok) {
    throw new Error(`Failed to queue rescan (${response.status})`);
  }
  return response.json();
}

export async function seedDemoData(): Promise<DemoSeedResponse> {
  const response = await fetch(buildApiUrl("/demo/seed"), {
    method: "POST",
  });
  if (!response.ok) {
    throw new Error(`Failed to load demo data (${response.status})`);
  }
  return response.json();
}

export function buildExportUrl(kind: "csv" | "json", filters: DashboardFilters) {
  return buildApiUrl(`/export/${kind}`, filtersToSearchParams({ ...filters, page: "1" }));
}
