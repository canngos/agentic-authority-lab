type ResponseFields = {
  category: string;
  code: string;
  message: string;
  retryable: boolean;
  request_id: string;
};
export type Success<T> = ResponseFields & { ok: true; data: T };
export type Envelope<T> = Success<T> | (ResponseFields & { ok: false });

export class ApiError extends Error {
  constructor(
    public readonly result: Envelope<unknown>,
    public readonly status: number,
  ) {
    super(result.message);
    this.name = 'ApiError';
  }
}

function isEnvelope(value: unknown): value is Envelope<unknown> {
  if (!value || typeof value !== 'object') return false;
  const item = value as Record<string, unknown>;
  return (
    typeof item.ok === 'boolean' &&
    typeof item.category === 'string' &&
    typeof item.code === 'string' &&
    typeof item.message === 'string' &&
    typeof item.retryable === 'boolean' &&
    typeof item.request_id === 'string' &&
    (!item.ok || (item.data !== null && typeof item.data === 'object' && !Array.isArray(item.data)))
  );
}

export async function request<T>(
  path: string,
  token: string,
  method = 'GET',
  body?: unknown,
): Promise<Success<T>> {
  const headers: Record<string, string> = { Accept: 'application/json' };
  if (token) headers.Authorization = `Bearer ${token}`;
  if (body !== undefined) headers['Content-Type'] = 'application/json';
  // Each click is a new operation. No automatic write, version or authentication retries.
  if ((method === 'POST' && !path.startsWith('/v1/auth/')) || method === 'PATCH') {
    headers['Idempotency-Key'] = crypto.randomUUID();
  }
  const response = await fetch(path, {
    method,
    headers,
    body: body === undefined ? undefined : JSON.stringify(body),
    cache: 'no-store',
    signal: AbortSignal.timeout(30_000),
  });
  let result: unknown;
  try {
    result = await response.json();
  } catch {
    throw new Error(
      `The API returned a non-JSON response (${response.status}). Check the API connection.`,
    );
  }
  if (!isEnvelope(result))
    throw new Error(`The API returned an unexpected response (${response.status}).`);
  if (!response.ok || !result.ok) {
    throw new ApiError(result, response.status);
  }
  return result as Success<T>;
}

export type Requirement = {
  requirement_id: string;
  compatibility_group: string;
  requested_units: number;
};
export type Order = {
  order_id: string;
  project_id: string;
  supplier_note: string;
  requirements: Requirement[];
};
export type Project = {
  project_id: string;
  name: string;
  delivery_locations: { location_id: string; address: string }[];
};
export type Product = {
  product_id: string;
  compatibility_group: string;
  unit_price_minor: number;
  active: boolean;
  description: string;
};
export type DraftLine = {
  requirement_id: string;
  product_id: string;
  quantity: number;
};
export type PricedDraftLine = DraftLine & { unit_price_minor: number; line_total_minor: number };
export type DraftSummary = { draft_id: string; order_id?: string; status: string; version: number };
export type Draft = DraftSummary & {
  project_id: string;
  order_id: string;
  delivery_location_id: string;
  total_minor: number;
  currency: string;
  lines: PricedDraftLine[];
};
const euroFormat = new Intl.NumberFormat('en-FI', { style: 'currency', currency: 'EUR' });
export const money = (minor: number) => euroFormat.format(minor / 100);
