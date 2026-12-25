"use server";

import { cookies } from "next/headers";
import { isDraftComplete, type MemoirDraft } from "@/lib/draft";
import { mapDraftToWrite } from "@/lib/db/map-draft";
import {
  BackendError,
  backendFetch,
  type HydratedMemory,
  type MemoryRecord,
  type PersistedMemoir,
  type PresignMediaResult,
} from "@/lib/backend";

const OWNER_COOKIE = "memoir_owner_id";
const MEMOIR_COOKIE = "memoir_active_id";

type BackendMediaItem = {
  id: string;
  kind: "photo" | "audio" | "video";
  caption: string | null;
  playback_ref: string;
  playback_url?: string | null;
  duration_seconds?: number | null;
};

type BackendMemory = {
  id: string;
  memoir_id: string;
  prompt_id: string | null;
  title: string | null;
  body_text: string | null;
  status: "draft" | "submitted";
  submitted_at: string | null;
  created_at: string;
  updated_at: string;
  media: BackendMediaItem[];
};

type BackendMemoirDetail = {
  id: string;
  owner_id: string;
  subject_name: string;
  subject_birth_date: string | null;
  subject_death_date: string | null;
  short_description: string;
  share_slug: string | null;
  status: string;
  access_mode: string;
  comment_permission: string;
};

function mapBackendMemory(m: BackendMemory): HydratedMemory {
  return {
    id: m.id,
    memoir_id: m.memoir_id,
    prompt_id: m.prompt_id,
    title: m.title,
    body_text: m.body_text,
    status: m.status,
    submitted_at: m.submitted_at,
    created_at: m.created_at,
    updated_at: m.updated_at,
    media: (m.media || []).map((item) => ({
      id: item.id,
      kind: item.kind,
      caption: item.caption,
      playback_url: item.playback_url || `/api/backend/storage/files/${item.id}`,
      duration_seconds: item.duration_seconds ?? null,
    })),
  };
}

async function setSessionCookies(ownerId: string, memoirId?: string | null) {
  const store = await cookies();
  store.set(OWNER_COOKIE, ownerId, {
    httpOnly: true,
    sameSite: "lax",
    path: "/",
    maxAge: 60 * 60 * 24 * 30,
  });
  if (memoirId) {
    store.set(MEMOIR_COOKIE, memoirId, {
      httpOnly: true,
      sameSite: "lax",
      path: "/",
      maxAge: 60 * 60 * 24 * 30,
    });
  }
}

async function resolveSession(requestedMemoirId?: string): Promise<{
  ownerId: string;
  memoirId: string;
}> {
  const store = await cookies();
  const cookieOwner = store.get(OWNER_COOKIE)?.value;
  const cookieMemoir = store.get(MEMOIR_COOKIE)?.value;

  if (cookieOwner && (requestedMemoirId || cookieMemoir)) {
    return {
      ownerId: cookieOwner,
      memoirId: requestedMemoirId || cookieMemoir!,
    };
  }

  const demo = await backendFetch<{
    owner_id: string;
    memoir_id: string;
    email: string;
  }>("/auth/demo");

  return {
    ownerId: cookieOwner || demo.owner_id,
    memoirId: requestedMemoirId || cookieMemoir || demo.memoir_id,
  };
}

export type CreateAccountInput = {
  draft: MemoirDraft;
  email: string;
  password: string;
};

export type CreateAccountResult =
  | ({ ok: true } & PersistedMemoir)
  | { ok: false; field: "email" | "password" | "draft"; message: string };

const EMAIL_PATTERN = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;

/**
 * The one write in the whole onboarding flow.
 */
export async function createOwnerAccount(
  input: CreateAccountInput
): Promise<CreateAccountResult> {
  const email = input.email.trim().toLowerCase();
  const password = input.password;

  if (!EMAIL_PATTERN.test(email)) {
    return {
      ok: false,
      field: "email",
      message: "That email address does not look right.",
    };
  }

  if (password.length < 8) {
    return {
      ok: false,
      field: "password",
      message: "Passwords need at least 8 characters.",
    };
  }

  if (!isDraftComplete(input.draft)) {
    return {
      ok: false,
      field: "draft",
      message: "The memoir still needs a name.",
    };
  }

  const displayName = email.split("@")[0];
  const write = mapDraftToWrite(input.draft, {
    id: "",
    displayName,
    email,
  });

  try {
    const res = await backendFetch<{
      owner_id: string;
      memoir_id: string;
      share_slug: string;
      invitation_token: string;
      rows_written: { table: string; count: number }[];
    }>("/auth/signup", {
      method: "POST",
      body: {
        email,
        password,
        display_name: write.profile.display_name,
        subject_name: write.memoir.subject_name,
        subject_birth_date: write.memoir.subject_birth_date,
        subject_death_date: write.memoir.subject_death_date,
        short_description: write.memoir.short_description,
        share_slug: write.memoir.share_slug,
        invitation_token_hash: write.memoir.invitation_token_hash,
        invitation_token: write.invitationToken,
        status: write.memoir.status,
        access_mode: write.memoir.access_mode,
        comment_permission: write.memoir.comment_permission,
        relationship_to_subject: write.ownerContributor.relationship_to_subject,
        consented_at: write.ownerContributor.consented_at,
        session_id: write.analyticsEvent.session_id,
        analytics_metadata: write.analyticsEvent.metadata,
      },
    });

    await setSessionCookies(res.owner_id, res.memoir_id);

    return {
      ok: true,
      ownerId: res.owner_id,
      memoirId: res.memoir_id,
      shareSlug: res.share_slug,
      invitationToken: res.invitation_token,
      rowsWritten: res.rows_written,
    };
  } catch (err: unknown) {
    if (err instanceof BackendError) {
      if (err.status === 409) {
        return { ok: false, field: "email", message: err.message };
      }
      return { ok: false, field: "draft", message: err.message };
    }
    return {
      ok: false,
      field: "draft",
      message: "Could not save your account right now.",
    };
  }
}

export type SignInResult =
  | { ok: true; ownerId?: string; memoirId?: string }
  | { ok: false; message: string };

/** The returning half of authentication. */
export async function signIn(
  email: string,
  password: string
): Promise<SignInResult> {
  try {
    const res = await backendFetch<{
      owner_id: string;
      memoir_id: string | null;
      display_name: string;
      email: string;
    }>("/auth/signin", {
      method: "POST",
      body: { email: email.trim().toLowerCase(), password },
    });

    await setSessionCookies(res.owner_id, res.memoir_id);

    return {
      ok: true,
      ownerId: res.owner_id,
      memoirId: res.memoir_id || undefined,
    };
  } catch (err: unknown) {
    if (err instanceof BackendError) {
      return { ok: false, message: err.message };
    }
    return {
      ok: false,
      message: "We could not match that email and password.",
    };
  }
}

export async function signOutAction(): Promise<void> {
  const store = await cookies();
  store.delete(OWNER_COOKIE);
  store.delete(MEMOIR_COOKIE);
}

/* =========================================================================
   Dashboard & Memory Server Actions
   ========================================================================= */

export type MemoirDashboardData = {
  memoir: {
    id: string;
    subjectName: string;
    birthDate: string | null;
    deathDate: string | null;
    dedication: string;
    status: string;
    shareSlug: string;
  };
  memories: HydratedMemory[];
  activeDraft: HydratedMemory | null;
};

export async function getDashboardData(
  memoirId?: string
): Promise<MemoirDashboardData | null> {
  try {
    const session = await resolveSession(memoirId);

    const [memoir, listRes] = await Promise.all([
      backendFetch<BackendMemoirDetail>(`/memoirs/${session.memoirId}`, {
        ownerId: session.ownerId,
      }),
      backendFetch<{ items: BackendMemory[] }>(
        `/memoirs/${session.memoirId}/memories`,
        {
          ownerId: session.ownerId,
        }
      ),
    ]);

    const allMemories = (listRes.items || []).map(mapBackendMemory);
    const submitted = allMemories.filter((m) => m.status === "submitted");
    const activeDraft =
      allMemories.find((m) => m.status === "draft") || null;

    return {
      memoir: {
        id: memoir.id,
        subjectName: memoir.subject_name || "Nadia",
        birthDate: memoir.subject_birth_date || null,
        deathDate: memoir.subject_death_date || null,
        dedication: memoir.short_description || "",
        status: memoir.status || "collecting",
        shareSlug: memoir.share_slug || "memoir",
      },
      memories: submitted,
      activeDraft,
    };
  } catch {
    return null;
  }
}

export async function saveMemoryDraftAction(input: {
  memoirId: string;
  memoryId?: string;
  title?: string | null;
  bodyText?: string | null;
  promptId?: string | null;
}): Promise<{ ok: boolean; memory?: MemoryRecord; error?: string }> {
  try {
    const session = await resolveSession(input.memoirId);
    let memory: BackendMemory;

    if (input.memoryId) {
      memory = await backendFetch<BackendMemory>(
        `/memoirs/${session.memoirId}/memories/${input.memoryId}`,
        {
          method: "PATCH",
          ownerId: session.ownerId,
          body: {
            title: input.title,
            body_text: input.bodyText,
            prompt_id: input.promptId,
          },
        }
      );
    } else {
      memory = await backendFetch<BackendMemory>(
        `/memoirs/${session.memoirId}/memories`,
        {
          method: "POST",
          ownerId: session.ownerId,
          body: {
            prompt_id: input.promptId ?? null,
          },
        }
      );

      if (input.title || input.bodyText) {
        memory = await backendFetch<BackendMemory>(
          `/memoirs/${session.memoirId}/memories/${memory.id}`,
          {
            method: "PATCH",
            ownerId: session.ownerId,
            body: {
              title: input.title,
              body_text: input.bodyText,
            },
          }
        );
      }
    }

    return { ok: true, memory: mapBackendMemory(memory) };
  } catch (err: unknown) {
    return { ok: false, error: (err as Error).message };
  }
}

export async function submitMemoryAction(input: {
  memoirId: string;
  memoryId: string;
}): Promise<{ ok: boolean; memory?: MemoryRecord; error?: string }> {
  try {
    const session = await resolveSession(input.memoirId);
    const memory = await backendFetch<BackendMemory>(
      `/memoirs/${session.memoirId}/memories/${input.memoryId}/submit`,
      {
        method: "POST",
        ownerId: session.ownerId,
      }
    );
    return { ok: true, memory: mapBackendMemory(memory) };
  } catch (err: unknown) {
    return { ok: false, error: (err as Error).message };
  }
}

export async function deleteMemoryAction(input: {
  memoirId: string;
  memoryId: string;
}): Promise<{ ok: boolean; error?: string }> {
  try {
    const session = await resolveSession(input.memoirId);
    await backendFetch<void>(
      `/memoirs/${session.memoirId}/memories/${input.memoryId}`,
      {
        method: "DELETE",
        ownerId: session.ownerId,
      }
    );
    return { ok: true };
  } catch (err: unknown) {
    return { ok: false, error: (err as Error).message };
  }
}

export async function presignMediaAction(input: {
  memoirId: string;
  kind: "photo" | "audio" | "video";
  filename: string;
  mimeType: string;
  byteSize: number;
  caption?: string | null;
}): Promise<{ ok: boolean; presign?: PresignMediaResult; error?: string }> {
  try {
    const session = await resolveSession(input.memoirId);
    const res = await backendFetch<{
      media_asset_id: string;
      upload_url: string;
      playback_url: string;
      storage_key: string;
      upload_method: "PUT";
      headers: Record<string, string>;
    }>(`/memoirs/${session.memoirId}/media/presign`, {
      method: "POST",
      ownerId: session.ownerId,
      body: {
        kind: input.kind,
        filename: input.filename,
        mime_type: input.mimeType,
        byte_size: input.byteSize,
        caption: input.caption ?? null,
      },
    });

    return {
      ok: true,
      presign: {
        mediaAssetId: res.media_asset_id,
        uploadUrl: res.upload_url,
        playbackUrl: res.playback_url,
        storageKey: res.storage_key,
        uploadMethod: res.upload_method,
        headers: res.headers,
      },
    };
  } catch (err: unknown) {
    return { ok: false, error: (err as Error).message };
  }
}

export async function completeMediaAction(input: {
  memoirId: string;
  mediaAssetId: string;
  caption?: string | null;
  durationSeconds?: number | null;
}): Promise<{ ok: boolean; error?: string }> {
  try {
    const session = await resolveSession(input.memoirId);
    await backendFetch(`/memoirs/${session.memoirId}/media/complete`, {
      method: "POST",
      ownerId: session.ownerId,
      body: {
        media_asset_id: input.mediaAssetId,
        caption: input.caption ?? null,
        duration_seconds: input.durationSeconds ?? null,
      },
    });
    return { ok: true };
  } catch (err: unknown) {
    return { ok: false, error: (err as Error).message };
  }
}

export async function attachMediaAction(input: {
  memoirId: string;
  memoryId: string;
  mediaAssetId: string;
}): Promise<{ ok: boolean; error?: string }> {
  try {
    const session = await resolveSession(input.memoirId);
    await backendFetch(
      `/memoirs/${session.memoirId}/memories/${input.memoryId}/media`,
      {
        method: "POST",
        ownerId: session.ownerId,
        body: { media_asset_id: input.mediaAssetId },
      }
    );
    return { ok: true };
  } catch (err: unknown) {
    return { ok: false, error: (err as Error).message };
  }
}

export async function detachMediaAction(input: {
  memoirId: string;
  memoryId: string;
  mediaAssetId: string;
}): Promise<{ ok: boolean; error?: string }> {
  try {
    const session = await resolveSession(input.memoirId);
    await backendFetch<void>(
      `/memoirs/${session.memoirId}/memories/${input.memoryId}/media/${input.mediaAssetId}`,
      {
        method: "DELETE",
        ownerId: session.ownerId,
      }
    );
    return { ok: true };
  } catch (err: unknown) {
    return { ok: false, error: (err as Error).message };
  }
}
