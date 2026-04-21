import { parseFilters } from "@appshelf/shared";

import { Dashboard } from "@/components/dashboard";

type PageProps = {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
};

export default async function HomePage({ searchParams }: PageProps) {
  const resolved = await searchParams;
  const initialFilters = parseFilters(resolved);

  return <Dashboard initialFilters={initialFilters} />;
}

