import { env } from "@/lib/config/env";

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
    readonly details?: unknown,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

type RequestOptions = Omit<RequestInit, "body" | "method"> & {
  body?: unknown;
  formData?: FormData;
};

/**
 * Executes one JSON or multipart API request.
 * @returns The decoded response contract; throws ApiError for non-success statuses.
 */
async function request<T>(path: string, method: string, options: RequestOptions = {}): Promise<T> {
  const { body, formData, headers, ...requestOptions } = options;
  const response = await fetch(`${env.apiBaseUrl}${path}`, {
    cache: "no-store",
    ...requestOptions,
    method,
    headers: {
      Accept: "application/json",
      ...(body === undefined || formData ? {} : { "Content-Type": "application/json" }),
      ...headers,
    },
    body: formData ?? (body === undefined ? undefined : JSON.stringify(body)),
  });

  if (!response.ok) {
    const details = await response.json().catch(() => undefined);
    const message =
      typeof details === "object" && details !== null && "detail" in details
        ? String(details.detail)
        : `Request failed with status ${response.status}.`;
    throw new ApiError(message, response.status, details);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return response.json() as Promise<T>;
}

export const apiClient = {
  get: <T>(path: string, options?: RequestOptions) => request<T>(path, "GET", options),
  post: <T>(path: string, body?: unknown, options?: RequestOptions) =>
    request<T>(path, "POST", { ...options, body }),
  put: <T>(path: string, body?: unknown, options?: RequestOptions) =>
    request<T>(path, "PUT", { ...options, body }),
  putForm: <T>(path: string, formData: FormData, options?: RequestOptions) =>
    request<T>(path, "PUT", { ...options, formData }),
  patch: <T>(path: string, body?: unknown, options?: RequestOptions) =>
    request<T>(path, "PATCH", { ...options, body }),
  delete: <T>(path: string, options?: RequestOptions) => request<T>(path, "DELETE", options),
};
