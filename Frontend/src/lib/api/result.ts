export type ApiResult<T> =
  | { ok: true; data: T }
  | { ok: false; error: unknown };

export async function captureApi<T>(load: () => Promise<T>): Promise<ApiResult<T>> {
  try {
    return { ok: true, data: await load() };
  } catch (error) {
    return { ok: false, error };
  }
}
