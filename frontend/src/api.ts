export interface SkillItem {
  id: number;
  slug: string;
  name: string;
  description: string;
  category: string;
  mode: string;
  source_type: 'default' | 'external' | 'custom';
  file_path: string;
  content: string;
  version: number;
  status: string;
  updated_at: string;
}

export interface SegmentItem {
  id: number;
  job_id: string;
  idx: number;
  start_sec: number;
  end_sec: number;
  speaker: string;
  original_text: string;
  translated_text: string;
  audio_path: string;
  audio_duration_sec: number;
  needs_regen: number;
  status: string;
}

export interface SceneItem {
  id?: number;
  idx: number;
  title: string;
  visual_prompt: string;
  narration_text: string;
  duration_sec: number;
  camera_motion: string;
  image_path?: string;
  audio_path?: string;
  status?: string;
}

export interface JobItem {
  id: string;
  mode: 'translate' | 'ai_film' | 'code_video';
  title: string;
  status: string;
  progress: number;
  current_step: string;
  source_url: string;
  platform: string;
  output_video_path: string;
  output_srt_path: string;
  code_project_dir: string;
  error_message: string;
  created_at: string;
  updated_at: string;
  segments?: SegmentItem[];
  scenes?: SceneItem[];
  code_files?: Record<string, string>;
  skill_snapshot?: Array<{ id: number; slug: string; name: string; version: number }>;
}

export interface HealthInfo {
  status: string;
  ffmpeg_available: boolean;
  ffmpeg_path: string;
  yt_dlp_version: string;
  skills_count: number;
  gemini_configured: boolean;
  cookies_configured: boolean;
}

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, init);
  if (!res.ok) {
    let msg = `HTTP ${res.status}`;
    try {
      const data = await res.json();
      msg = data.detail || JSON.stringify(data);
    } catch {
      msg = await res.text();
    }
    throw new Error(msg);
  }
  return res.json() as Promise<T>;
}

export const api = {
  health: () => request<HealthInfo>('/api/health'),
  listSkills: () => request<SkillItem[]>('/api/skills'),
  rescanSkills: () => request<{ synced: number; total: number }>('/api/skills/rescan', { method: 'POST' }),
  createSkill: (payload: { name: string; description: string; category: string; mode: string; content: string }) =>
    request<SkillItem>('/api/skills', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  updateSkill: (id: number, payload: Partial<SkillItem>) =>
    request<SkillItem>(`/api/skills/${id}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  importSkill: (markdown: string, mode = 'all') =>
    request<SkillItem>('/api/skills/import', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ markdown, mode }),
    }),
  analyzeSource: (raw_text: string) =>
    request<{
      url: string;
      platform: string;
      verified: boolean;
      needs_auth: boolean;
      error?: string;
      metadata: { title?: string; uploader?: string; duration_sec?: number; extractor?: string; subtitles?: string[] };
    }>('/api/sources/analyze', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ raw_text }),
    }),
  listJobs: () => request<JobItem[]>('/api/jobs'),
  getJob: (id: string) => request<JobItem>(`/api/jobs/${id}`),
  deleteJob: (id: string) => request<{ deleted: boolean }>(`/api/jobs/${id}`, { method: 'DELETE' }),
  createTranslateJob: (payload: {
    raw_input: string;
    title?: string;
    skill_ids: (string | number)[];
    burn_subtitles: boolean;
    voice?: string;
    edge_voice?: string;
  }) =>
    request<JobItem>('/api/jobs/translate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  uploadTranslateJob: (form: FormData) =>
    request<JobItem>('/api/jobs/translate/upload', {
      method: 'POST',
      body: form,
    }),
  updateSegment: (jobId: string, segId: number, payload: { translated_text: string }) =>
    request<SegmentItem>(`/api/jobs/${jobId}/segments/${segId}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  rerenderTranslate: (jobId: string) =>
    request<{ ok: boolean }>(`/api/jobs/${jobId}/rerender`, { method: 'POST' }),
  createAiFilm: (payload: {
    idea: string;
    title?: string;
    aspect_ratio: string;
    num_scenes: number;
    skill_ids: (string | number)[];
    burn_subtitles: boolean;
    auto_render: boolean;
  }) =>
    request<JobItem>('/api/jobs/ai-film', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  updateScenes: (jobId: string, scenes: SceneItem[]) =>
    request<JobItem>(`/api/jobs/${jobId}/scenes`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ scenes }),
    }),
  renderFilm: (jobId: string) =>
    request<{ ok: boolean }>(`/api/jobs/${jobId}/render-film`, { method: 'POST' }),
  createCodeVideo: (payload: {
    idea: string;
    title?: string;
    aspect_ratio: string;
    duration_sec: number;
    skill_ids: (string | number)[];
  }) =>
    request<JobItem>('/api/jobs/code-video', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  getSettings: () => request<Record<string, string>>('/api/settings'),
  updateSettings: (payload: Record<string, string>) =>
    request<Record<string, string>>('/api/settings', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  uploadCookies: (content: string) =>
    request<{ ok: boolean; bytes: number }>('/api/settings/cookies', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ content }),
    }),
};
