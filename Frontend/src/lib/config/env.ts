function requiredPublicUrl(value: string | undefined, fallback: string) {
  const resolvedValue = value ?? fallback;

  try {
    return new URL(resolvedValue).toString().replace(/\/$/, "");
  } catch {
    throw new Error("NEXT_PUBLIC_API_BASE_URL must be a valid absolute URL.");
  }
}

export const env = {
  apiBaseUrl: requiredPublicUrl(
    process.env.NEXT_PUBLIC_API_BASE_URL,
    "http://localhost:8000/api/v1",
  ),
} as const;
