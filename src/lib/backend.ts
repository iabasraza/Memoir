export type MediaItem = {
  id: string;
  kind: "photo" | "audio" | "video";
  caption: string | null;
  playback_url: string;
  duration_seconds?: number | null;
};

export type MemoryRecord = {
  id: string;
  memoir_id: string;
  prompt_id: string | null;
  title: string | null;
  body_text: string | null;
  status: "draft" | "submitted";
  submitted_at: string | null;
  created_at: string;
  updated_at: string;
};

export type HydratedMemory = MemoryRecord & {
  media: MediaItem[];
};

export type PersistedMemoir = {
  ownerId: string;
  memoirId: string;
  shareSlug: string;
  invitationToken: string;
  rowsWritten: { table: string; count: number }[];
};

export type PresignMediaResult = {
  mediaAssetId: string;
  uploadUrl: string;
  storageKey: string;
  playbackUrl: string;
  uploadMethod: "PUT";
  headers: Record<string, string>;
};

export class BackendError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.name = "BackendError";
    this.status = status;
  }
}

export function getBackendBaseUrl(): string {
  return (process.env.BACKEND_URL || "http://127.0.0.1:8000").replace(/\/+$/, "");
}

export async function backendFetch<T>(
  path: string,
  options: {
    method?: string;
    ownerId?: string;
    body?: unknown;
  } = {}
): Promise<T> {
  const url = `${getBackendBaseUrl()}${path}`;
  const headers: Record<string, string> = {};
  if (options.ownerId) {
    headers["X-Owner-Id"] = options.ownerId;
  }
  if (options.body !== undefined) {
    headers["Content-Type"] = "application/json";
  }

  let response: Response;
  try {
    response = await fetch(url, {
      method: options.method || "GET",
      headers,
      body: options.body !== undefined ? JSON.stringify(options.body) : undefined,
      cache: "no-store",
    });
  } catch {
    throw new BackendError(
      503,
      "Unable to reach the Memoir backend service. Make sure the FastAPI server is running."
    );
  }

  if (response.status === 204) {
    return undefined as T;
  }

  let payload: unknown = null;
  try {
    payload = await response.json();
  } catch {
    payload = null;
  }

  if (!response.ok) {
    const detail =
      payload && typeof payload === "object" && "detail" in payload && typeof payload.detail === "string"
        ? payload.detail
        : `Request failed with status ${response.status}`;
    throw new BackendError(response.status, detail);
  }

  return payload as T;
}
