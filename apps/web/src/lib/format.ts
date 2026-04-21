export function formatDate(value: string | null) {
  if (!value) {
    return "Unknown";
  }

  return new Intl.DateTimeFormat("en", {
    year: "numeric",
    month: "short",
    day: "numeric",
  }).format(new Date(value));
}

export function formatDateTime(value: string | null) {
  if (!value) {
    return "Never";
  }

  return new Intl.DateTimeFormat("en", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(new Date(value));
}

export function formatStaleDays(days: number | null) {
  if (days === null) {
    return "n/a";
  }

  return `${days.toLocaleString()} days`;
}

export function badgeTone(value: string) {
  const normalized = value.toLowerCase();
  if (normalized.includes("error")) {
    return "danger";
  }
  if (normalized.includes("queue") || normalized.includes("running")) {
    return "warning";
  }
  if (normalized.includes("success")) {
    return "success";
  }
  return "neutral";
}

