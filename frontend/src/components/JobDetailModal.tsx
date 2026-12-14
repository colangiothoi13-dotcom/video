import { useEffect, useState } from 'react';
import {
  CheckCircle2,
  Code2,
  Download,
  Film,
  Loader2,
  RefreshCw,
  Save,
  Trash2,
  X,
} from 'lucide-react';
import { api, JobItem, SceneItem, SegmentItem } from '../api';

interface Props {
  jobId: string;
  onClose: () => void;
  onUpdated: () => void;
}

export function JobDetailModal({ jobId, onClose, onUpdated }: Props) {
  const [job, setJob] = useState<JobItem | null>(null);
  const [segments, setSegments] = useState<SegmentItem[]>([]);
  const [scenes, setScenes] = useState<SceneItem[]>([]);
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState('');

  const load = async () => {
    const data = await api.getJob(jobId);
    setJob(data);
    setSegments(data.segments || []);
    setScenes(data.scenes || []);
  };

  useEffect(() => {
    load();
    const timer = setInterval(() => {
      load().catch(() => {});
    }, 2500);
    return () => clearInterval(timer);
  }, [jobId]);

  if (!job) {
    return (
      <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4">
        <div className="rounded-xl bg-slate-900 p-6 text-slate-300 flex items-center gap-3">
          <Loader2 className="h-5 w-5 animate-spin text-sky-400" />
          Đang tải chi tiết công việc...
        </div>
      </div>
    );
  }

  const saveSegment = async (seg: SegmentItem) => {
    setBusy(true);
    try {
      await api.updateSegment(job.id, seg.id, { translated_text: seg.translated_text });
      setNotice(`Đã lưu đoạn #${seg.idx + 1}. Bấm "Render lại video" để cập nhật MP4.`);
      await load();
    } finally {
      setBusy(false);
    }
  };

  const handleRerender = async () => {
    setBusy(true);
    try {
      await api.rerenderTranslate(job.id);
      setNotice('Đang tạo lại giọng cho các đoạn đã sửa và xuất MP4 mới...');
      await load();
      onUpdated();
    } finally {
      setBusy(false);
    }
  };

  const handleSaveScenesAndRender = async (renderAfter: boolean) => {
    setBusy(true);
    try {
      await api.updateScenes(job.id, scenes);
      if (renderAfter) {
        await api.renderFilm(job.id);
        setNotice('Đang sinh ảnh, lồng tiếng và ghép phim ngắn MP4...');
      } else {
        setNotice('Đã lưu thay đổi phân cảnh.');
      }
      await load();
      onUpdated();
    } finally {
      setBusy(false);
    }
  };

  const handleDelete = async () => {
    setBusy(true);
    try {
      await api.deleteJob(job.id);
      onUpdated();
      onClose();
    } finally {
      setBusy(false);
    }
  };

  const isCompleted = job.status === 'completed';

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 p-4 overflow-y-auto">
      <div className="w-full max-w-5xl rounded-2xl border border-slate-800 bg-slate-900 shadow-2xl overflow-hidden my-8">
        <div className="flex items-center justify-between border-b border-slate-800 px-6 py-4">
          <div>
            <div className="flex items-center gap-2">
              <span className="rounded-full bg-sky-500/20 px-2.5 py-0.5 text-xs font-medium text-sky-300 uppercase">
                {job.mode}
              </span>
              <span className="text-xs text-slate-400">#{job.id}</span>
            </div>
            <h2 className="mt-1 text-lg font-semibold text-white line-clamp-1">{job.title}</h2>
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={handleDelete}
              disabled={busy}
              className="rounded-lg border border-rose-500/30 bg-rose-500/10 px-3 py-1.5 text-xs text-rose-300 hover:bg-rose-500/20 flex items-center gap-1"
            >
              <Trash2 className="h-3.5 w-3.5" /> Xóa
            </button>
            <button
              onClick={onClose}
              className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-800 hover:text-white"
            >
              <X className="h-5 w-5" />
            </button>
          </div>
        </div>

        <div className="p-6 space-y-6 max-h-[80vh] overflow-y-auto">
          {/* Status bar */}
          <div className="rounded-xl border border-slate-800 bg-slate-950/60 p-4">
            <div className="flex items-center justify-between text-sm">
              <span className="text-slate-300 font-medium">{job.current_step || job.status}</span>
              <span className="text-sky-400 font-semibold">{job.progress}%</span>
            </div>
            <div className="mt-2 h-2 w-full rounded-full bg-slate-800 overflow-hidden">
              <div
                className={`h-full transition-all ${
                  job.status === 'failed'
                    ? 'bg-rose-500'
                    : isCompleted
                      ? 'bg-emerald-500'
                      : 'bg-sky-500'
                }`}
                style={{ width: `${job.progress}%` }}
              />
            </div>
            {job.error_message && (
              <pre className="mt-3 whitespace-pre-wrap rounded-lg bg-rose-950/50 border border-rose-500/30 p-3 text-xs text-rose-200">
                {job.error_message}
              </pre>
            )}
            {notice && (
              <div className="mt-3 rounded-lg bg-sky-950/50 border border-sky-500/30 px-3 py-2 text-xs text-sky-200 flex items-center gap-2">
                <CheckCircle2 className="h-4 w-4 text-sky-400 shrink-0" />
                {notice}
              </div>
            )}
          </div>

          {/* Completed Video Player */}
          {isCompleted && job.output_video_path && (
            <div className="space-y-3">
              <video
                key={job.updated_at}
                controls
                className="w-full max-h-[420px] rounded-xl bg-black border border-slate-800"
                src={`/api/media/${job.id}/output.mp4?t=${encodeURIComponent(job.updated_at)}`}
              />
              <div className="flex flex-wrap gap-3">
                <a
                  href={`/api/media/${job.id}/output.mp4`}
                  download
                  className="inline-flex items-center gap-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 px-4 py-2 text-sm font-medium text-white"
                >
                  <Download className="h-4 w-4" /> Tải MP4
                </a>
                {job.output_srt_path && (
                  <a
                    href={`/api/media/${job.id}/subtitles.srt`}
                    download
                    className="inline-flex items-center gap-2 rounded-lg border border-slate-700 bg-slate-800 hover:bg-slate-700 px-4 py-2 text-sm font-medium text-slate-200"
                  >
                    <Download className="h-4 w-4" /> Tải Phụ đề (.SRT)
                  </a>
                )}
              </div>
            </div>
          )}

          {/* Code Video Live Preview */}
          {job.mode === 'code_video' && job.code_project_dir && (
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-semibold text-slate-200 flex items-center gap-2">
                  <Code2 className="h-4 w-4 text-violet-400" /> Xem trước Video Code (HyperFrames HTML5)
                </h3>
                <a
                  href={`/api/jobs/${job.id}/code-preview`}
                  target="_blank"
                  rel="noreferrer"
                  className="text-xs text-sky-400 hover:underline"
                >
                  Mở tab riêng ↗
                </a>
              </div>
              <iframe
                title="Code Video Preview"
                src={`/api/jobs/${job.id}/code-preview`}
                className="w-full h-[420px] rounded-xl border border-slate-800 bg-black"
              />
              {job.code_files &&
                Object.entries(job.code_files).map(([fname, code]) => (
                  <details key={fname} className="rounded-xl border border-slate-800 bg-slate-950 p-3">
                    <summary className="cursor-pointer text-xs font-medium text-slate-300">
                      Xem mã nguồn: {fname}
                    </summary>
                    <pre className="mt-3 max-h-64 overflow-auto text-xs text-slate-300">{code}</pre>
                  </details>
                ))}
            </div>
          )}

          {/* Mode 1 Segment Editor */}
          {job.mode === 'translate' && segments.length > 0 && (
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-semibold text-slate-200">
                  Lời thoại & Bản dịch ({segments.length} đoạn)
                </h3>
                <button
                  onClick={handleRerender}
                  disabled={busy}
                  className="inline-flex items-center gap-2 rounded-lg bg-sky-600 hover:bg-sky-500 px-3 py-1.5 text-xs font-medium text-white disabled:opacity-50"
                >
                  <RefreshCw className="h-3.5 w-3.5" /> Lưu & Render lại đoạn sửa
                </button>
              </div>
              <div className="space-y-2">
                {segments.map((seg, i) => (
                  <div
                    key={seg.id}
                    className="rounded-xl border border-slate-800 bg-slate-950/60 p-3 space-y-2"
                  >
                    <div className="flex items-center justify-between text-xs text-slate-400">
                      <span>
                        #{i + 1} · {seg.start_sec.toFixed(1)}s → {seg.end_sec.toFixed(1)}s{' '}
                        {seg.speaker ? `· ${seg.speaker}` : ''}
                      </span>
                      {seg.needs_regen ? (
                        <span className="text-amber-400">Chưa render lại</span>
                      ) : (
                        <span className="text-emerald-400">Đã có tiếng</span>
                      )}
                    </div>
                    <p className="text-xs text-slate-400">{seg.original_text}</p>
                    <div className="flex gap-2">
                      <input
                        type="text"
                        value={seg.translated_text}
                        onChange={(e) => {
                          const val = e.target.value;
                          setSegments((prev) =>
                            prev.map((s) => (s.id === seg.id ? { ...s, translated_text: val } : s)),
                          );
                        }}
                        className="flex-1 rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-sm text-white focus:border-sky-500 focus:outline-none"
                      />
                      <button
                        onClick={() => saveSegment(seg)}
                        disabled={busy}
                        className="rounded-lg border border-slate-700 bg-slate-800 hover:bg-slate-700 px-3 py-1.5 text-xs text-slate-200 flex items-center gap-1"
                      >
                        <Save className="h-3.5 w-3.5" /> Lưu
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Mode 2A Storyboard Editor */}
          {job.mode === 'ai_film' && scenes.length > 0 && (
            <div className="space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="text-sm font-semibold text-slate-200 flex items-center gap-2">
                  <Film className="h-4 w-4 text-amber-400" /> Kịch bản phân cảnh ({scenes.length} cảnh)
                </h3>
                <div className="flex gap-2">
                  <button
                    onClick={() => handleSaveScenesAndRender(false)}
                    disabled={busy}
                    className="rounded-lg border border-slate-700 bg-slate-800 hover:bg-slate-700 px-3 py-1.5 text-xs text-slate-200 flex items-center gap-1"
                  >
                    <Save className="h-3.5 w-3.5" /> Lưu kịch bản
                  </button>
                  <button
                    onClick={() => handleSaveScenesAndRender(true)}
                    disabled={busy}
                    className="rounded-lg bg-amber-600 hover:bg-amber-500 px-3 py-1.5 text-xs font-medium text-white flex items-center gap-1"
                  >
                    <Film className="h-3.5 w-3.5" /> Render MP4 từ phân cảnh
                  </button>
                </div>
              </div>
              <div className="grid gap-3 md:grid-cols-2">
                {scenes.map((sc, i) => (
                  <div
                    key={sc.idx}
                    className="rounded-xl border border-slate-800 bg-slate-950/60 p-3 space-y-2"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <input
                        value={sc.title}
                        onChange={(e) => {
                          const v = e.target.value;
                          setScenes((prev) => prev.map((x, idx) => (idx === i ? { ...x, title: v } : x)));
                        }}
                        className="flex-1 rounded bg-slate-900 border border-slate-700 px-2 py-1 text-xs font-semibold text-white"
                      />
                      <select
                        value={sc.camera_motion}
                        onChange={(e) => {
                          const v = e.target.value;
                          setScenes((prev) =>
                            prev.map((x, idx) => (idx === i ? { ...x, camera_motion: v } : x)),
                          );
                        }}
                        className="rounded bg-slate-900 border border-slate-700 px-2 py-1 text-xs text-slate-200"
                      >
                        <option value="zoom_in">Zoom In</option>
                        <option value="zoom_out">Zoom Out</option>
                        <option value="pan_left">Pan Left</option>
                        <option value="pan_right">Pan Right</option>
                        <option value="static">Static</option>
                      </select>
                    </div>
                    {sc.image_path && (
                      <img
                        src={`/api/media/${job.id}/scene_${sc.idx}.png?t=${encodeURIComponent(job.updated_at)}`}
                        alt={sc.title}
                        className="w-full h-36 object-cover rounded-lg border border-slate-800"
                      />
                    )}
                    <label className="block text-[11px] text-slate-400">Prompt hình ảnh (EN)</label>
                    <textarea
                      rows={2}
                      value={sc.visual_prompt}
                      onChange={(e) => {
                        const v = e.target.value;
                        setScenes((prev) =>
                          prev.map((x, idx) => (idx === i ? { ...x, visual_prompt: v } : x)),
                        );
                      }}
                      className="w-full rounded bg-slate-900 border border-slate-700 px-2 py-1 text-xs text-slate-200"
                    />
                    <label className="block text-[11px] text-slate-400">Lời dẫn tiếng Việt</label>
                    <textarea
                      rows={2}
                      value={sc.narration_text}
                      onChange={(e) => {
                        const v = e.target.value;
                        setScenes((prev) =>
                          prev.map((x, idx) => (idx === i ? { ...x, narration_text: v } : x)),
                        );
                      }}
                      className="w-full rounded bg-slate-900 border border-slate-700 px-2 py-1 text-xs text-white"
                    />
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
