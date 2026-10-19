/**
 * Adds only defined query values to a path and lets URLSearchParams handle escaping.
 * @returns The original path when no values remain, otherwise a query-string path.
 */
export function withQuery(
  path: string,
  values: Record<string, string | number | boolean | null | undefined>,
) {
  const query = new URLSearchParams();

  for (const [key, value] of Object.entries(values)) {
    if (value !== undefined && value !== null && value !== "") {
      query.set(key, String(value));
    }
  }

  const serialized = query.toString();
  return serialized ? `${path}?${serialized}` : path;
}
