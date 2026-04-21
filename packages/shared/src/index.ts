export const STORE_OPTIONS = [
  { label: "Google Play", value: "google_play" },
  { label: "Apple App Store", value: "app_store" },
  { label: "Both stores", value: "both" },
] as const;

export const CONTENT_TYPE_OPTIONS = [
  { label: "Apps", value: "apps" },
  { label: "Games", value: "games" },
  { label: "Both", value: "both" },
] as const;

export const COMPARISON_MODE_OPTIONS = [
  { label: "Before selected date", value: "before" },
  { label: "After selected date", value: "after" },
  { label: "On selected period", value: "on" },
  { label: "Between two dates", value: "between" },
] as const;

export const SORT_OPTIONS = [
  { label: "Oldest update first", value: "oldest_update" },
  { label: "Newest update first", value: "newest_update" },
  { label: "App name", value: "app_name" },
  { label: "Developer name", value: "developer_name" },
  { label: "Stale days", value: "stale_days" },
] as const;

export const MONTH_OPTIONS = [
  { label: "January", value: "1" },
  { label: "February", value: "2" },
  { label: "March", value: "3" },
  { label: "April", value: "4" },
  { label: "May", value: "5" },
  { label: "June", value: "6" },
  { label: "July", value: "7" },
  { label: "August", value: "8" },
  { label: "September", value: "9" },
  { label: "October", value: "10" },
  { label: "November", value: "11" },
  { label: "December", value: "12" },
] as const;

export type StoreValue = (typeof STORE_OPTIONS)[number]["value"];
export type ContentTypeValue = (typeof CONTENT_TYPE_OPTIONS)[number]["value"];
export type ComparisonModeValue = (typeof COMPARISON_MODE_OPTIONS)[number]["value"];
export type SortValue = (typeof SORT_OPTIONS)[number]["value"];

export type DashboardFilters = {
  store: StoreValue;
  content_type: ContentTypeValue;
  comparison_mode: ComparisonModeValue;
  sort_by: SortValue;
  sort_order: "asc" | "desc";
  developer_name: string;
  app_name: string;
  genre: string;
  country: string;
  year: string;
  month: string;
  day: string;
  exact_date: string;
  start_date: string;
  end_date: string;
  page: string;
  page_size: string;
};

export const DEFAULT_FILTERS: DashboardFilters = {
  store: "both",
  content_type: "games",
  comparison_mode: "before",
  sort_by: "oldest_update",
  sort_order: "asc",
  developer_name: "",
  app_name: "",
  genre: "",
  country: "",
  year: "",
  month: "",
  day: "",
  exact_date: "",
  start_date: "",
  end_date: "",
  page: "1",
  page_size: "25",
};

export type FiltersOptionsResponse = {
  developers: string[];
  genres: string[];
  countries: string[];
  years: number[];
};

export type ResultRow = {
  id: number;
  app_name: string;
  store: "google_play" | "app_store";
  content_type: "app" | "game" | null;
  genre: string | null;
  developer_name: string | null;
  last_update_date: string | null;
  stale_days: number | null;
  support_email: string | null;
  developer_website: string | null;
  developer_phone: string | null;
  developer_phone_display: string;
  developer_address: string | null;
  store_url: string | null;
  icon_url: string | null;
  country: string | null;
  support_url: string | null;
  privacy_url: string | null;
  contact_source: string;
  scan_status: string;
  last_scanned_at: string | null;
};

export type ScanRecord = {
  id: number;
  status: string;
  source_type: string;
  scanned_at: string;
  error_message: string | null;
  raw_snapshot_path: string | null;
};

export type ResultsResponse = {
  items: ResultRow[];
  total: number;
  page: number;
  page_size: number;
};

export type DemoSeedResponse = {
  created_or_updated: number;
  message: string;
};

export type ResultDetails = ResultRow & {
  scans: ScanRecord[];
};

export type ScanRequest = {
  store: StoreValue;
  content_type: ContentTypeValue;
  search_term?: string | null;
  category?: string | null;
  country?: string | null;
  limit?: number;
};

export const QUICK_PRESETS = [
  {
    key: "games-jan-2024",
    label: "Games before Jan 2024",
    filters: {
      comparison_mode: "before",
      content_type: "games",
      year: "2024",
      month: "1",
    },
  },
  {
    key: "apps-jun-2023",
    label: "Apps before Jun 2023",
    filters: {
      comparison_mode: "before",
      content_type: "apps",
      year: "2023",
      month: "6",
    },
  },
  {
    key: "all-2021-2023",
    label: "All between 2021 and 2023",
    filters: {
      comparison_mode: "between",
      content_type: "both",
      start_date: "2021-01-01",
      end_date: "2023-12-31",
    },
  },
] as const;

export function filtersToSearchParams(filters: DashboardFilters): URLSearchParams {
  const params = new URLSearchParams();

  Object.entries(filters).forEach(([key, value]) => {
    if (value !== "") {
      params.set(key, value);
    }
  });

  return params;
}

export function parseFilters(
  source: URLSearchParams | Record<string, string | string[] | undefined>,
): DashboardFilters {
  const read = (key: keyof DashboardFilters) => {
    if (source instanceof URLSearchParams) {
      return source.get(key) ?? "";
    }

    const value = source[key];
    return Array.isArray(value) ? value[0] ?? "" : value ?? "";
  };

  return {
    ...DEFAULT_FILTERS,
    store: (read("store") as StoreValue) || DEFAULT_FILTERS.store,
    content_type: (read("content_type") as ContentTypeValue) || DEFAULT_FILTERS.content_type,
    comparison_mode:
      (read("comparison_mode") as ComparisonModeValue) || DEFAULT_FILTERS.comparison_mode,
    sort_by: (read("sort_by") as SortValue) || DEFAULT_FILTERS.sort_by,
    sort_order: (read("sort_order") as "asc" | "desc") || DEFAULT_FILTERS.sort_order,
    developer_name: read("developer_name"),
    app_name: read("app_name"),
    genre: read("genre"),
    country: read("country") || DEFAULT_FILTERS.country,
    year: read("year"),
    month: read("month"),
    day: read("day"),
    exact_date: read("exact_date"),
    start_date: read("start_date"),
    end_date: read("end_date"),
    page: read("page") || DEFAULT_FILTERS.page,
    page_size: read("page_size") || DEFAULT_FILTERS.page_size,
  };
}

export function formatStore(value: string) {
  return value === "google_play" ? "Google Play" : "Apple App Store";
}

export function formatContentType(value: string | null) {
  if (value === "game") {
    return "Game";
  }

  if (value === "app") {
    return "App";
  }

  return "Unknown";
}

export function buildDateFilterSummary(filters: DashboardFilters) {
  if (filters.comparison_mode === "between") {
    if (filters.start_date && filters.end_date) {
      return `Between ${filters.start_date} and ${filters.end_date}`;
    }
    return "Range mode active";
  }

  if (filters.exact_date) {
    return `${filters.comparison_mode} ${filters.exact_date}`;
  }

  if (filters.year && filters.month && filters.day) {
    return `${filters.comparison_mode} ${filters.year}-${filters.month.padStart(2, "0")}-${filters.day.padStart(2, "0")}`;
  }

  if (filters.year && filters.month) {
    return `${filters.comparison_mode} ${MONTH_OPTIONS[Number(filters.month) - 1]?.label ?? "month"} ${filters.year}`;
  }

  if (filters.year) {
    return `${filters.comparison_mode} year ${filters.year}`;
  }

  return "No date filter";
}
