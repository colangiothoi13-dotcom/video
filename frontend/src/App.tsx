import { useEffect, useState } from 'react';
import {
  Bot,
  Clapperboard,
  Code2,
  FileUp,
  FolderSync,
  Languages,
  Layers,
  Link2,
  Play,
  Plus,
  Settings as SettingsIcon,
  Sparkles,
  Wrench,
} from 'lucide-react';
import { api, HealthInfo, JobItem, SkillItem } from './api';
import { JobDetailModal } from './components/JobDetailModal';

type Tab = 'translate' | 'studio' | 'jobs' | 'skills' | 'settings';

export default function App() {
  const [tab, setTab] = useState<Tab>('translate');
  const [health, setHealth] = useState<HealthInfo | null>(null);
  const [skills, setSkills] = useState<SkillItem[]>([]);
  const [jobs, setJobs] = useState<JobItem[]>([]);
  const [selectedJobId, setSelectedJobId] = useState<string | null>(null);
  const [toast, setToast] = useState<{ type: 'ok' | 'err'; text: string } | null>(null);

  // Translate tab state
  const [rawUrlText, setRawUrlText] = useState('');
  const [analyzeResult, setAnalyzeResult] = useState<any>(null);
  const [translateSkills, setTranslateSkills] = useState<string[]>([
    'zh-vi-translation',
    'vietnamese-narration',
  ]);
  const [burnSubs, setBurnSubs] = useState(true);
  const [uploadFile, setUploadFile] = useState<File | null>(null);

  // Studio tab state (AI Film + Code Video)
  const [studioMode, setStudioMode] = useState<'ai_film' | 'code_video'>('ai_film');
  const [ideaText, setIdeaText] = useState('');
  const [aspectRatio, setAspectRatio] = useState<'16:9' | '9:16'>('16:9');
  const [numScenes, setNumScenes] = useState(4);
  const [durationSec, setDurationSec] = useState(12);
  const [filmSkills, setFilmSkills] = useState<string[]>(['ai-film-storyboard', 'vietnamese-narration']);
  const [codeSkillSlug, setCodeSkillSlug] = useState<string>('ext-hyperframes');

  // Skills tab state
  const [skillFilter, setSkillFilter] = useState<'all' | 'default' | 'external' | 'custom'>('all');
  const [activeSkill, setActiveSkill] = useState<SkillItem | null>(null);
  const [newSkillOpen, setNewSkillOpen] = useState(false);
  const [newSkillName, setNewSkillName] = useState('');
  const [newSkillMode, setNewSkillMode] = useState('all');
  const [newSkillContent, setNewSkillContent] = useState('');

  // Settings tab state
  const [settings, setSettings] = useState<Record<string, string>>({});
  const [apiKeyInput, setApiKeyInput] = useState('');
  const [cookiesText, setCookiesText] = useState('');
  const [loading, setLoading] = useState(false);

  const notify = (type: 'ok' | 'err', text: string) => {
    setToast({ type, text });
    setTimeout(() => setToast(null), 5000);
  };

  const refreshAll = async () => {
    try {
      const [h, s, j, st] = await Promise.all([
        api.health(),
        api.listSkills(),
        api.listJobs(),
        api.getSettings(),
      ]);
      setHealth(h);
      setSkills(s);
      setJobs(j);
      setSettings(st);
      const firstExt = s.find((item) => item.source_type === 'external');
      if (firstExt && !s.some((item) => item.slug === codeSkillSlug)) {
        setCodeSkillSlug(firstExt.slug);
      }
    } catch (err: any) {
      notify('err', err.message || 'Không thể kết nối backend');
    }
  };

  useEffect(() => {
    refreshAll();
    const timer = setInterval(() => {
      api.listJobs().then(setJobs).catch(() => {});
    }, 4000);
    return () => clearInterval(timer);
  }, []);

  const handleAnalyzeUrl = async () => {
    if (!rawUrlText.trim()) return;
    setLoading(true);
    try {
      const res = await api.analyzeSource(rawUrlText);
      setAnalyzeResult(res);
      notify(res.verified ? 'ok' : 'err', res.verified ? 'Đã phân tích link thành công!' : res.error || 'Chưa xác minh được link');
    } catch (err: any) {
      notify('err', err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleCreateTranslate = async () => {
    setLoading(true);
    try {
      let job: JobItem;
      if (uploadFile) {
        const form = new FormData();
        form.append('file', uploadFile);
        form.append('title', uploadFile.name);
        form.append('skill_ids_json', JSON.stringify(translateSkills));
        form.append('burn_subtitles', String(burnSubs));
        job = await api.uploadTranslateJob(form);
        setUploadFile(null);
      } else {
        if (!rawUrlText.trim()) throw new Error('Hãy dán link video hoặc chọn file MP4.');
        job = await api.createTranslateJob({
          raw_input: rawUrlText,
          title: analyzeResult?.metadata?.title || '',
          skill_ids: translateSkills,
          burn_subtitles: burnSubs,
        });
      }
      notify('ok', `Đã tạo tác vụ dịch #${job.id}`);
      setSelectedJobId(job.id);
      setTab('jobs');
      refreshAll();
    } catch (err: any) {
      notify('err', err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleCreateStudioJob = async (autoRender: boolean) => {
    if (!ideaText.trim()) {
      notify('err', 'Hãy nhập ý tưởng hoặc kịch bản trước.');
      return;
    }
    setLoading(true);
    try {
      const job =
        studioMode === 'ai_film'
          ? await api.createAiFilm({
              idea: ideaText,
              aspect_ratio: aspectRatio,
              num_scenes: numScenes,
              skill_ids: filmSkills,
              burn_subtitles: burnSubs,
              auto_render: autoRender,
            })
          : await api.createCodeVideo({
              idea: ideaText,
              aspect_ratio: aspectRatio,
              duration_sec: durationSec,
              skill_ids: [codeSkillSlug],
            });
      notify('ok', `Đã khởi tạo tác vụ #${job.id}`);
      setSelectedJobId(job.id);
      setTab('jobs');
      refreshAll();
    } catch (err: any) {
      notify('err', err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleSaveSkillEdit = async () => {
    if (!activeSkill) return;
    setLoading(true);
    try {
      const updated = await api.updateSkill(activeSkill.id, {
        name: activeSkill.name,
        description: activeSkill.description,
        content: activeSkill.content,
        status: 'published',
      });
      setActiveSkill(updated);
      notify('ok', `Đã xuất bản skill ${updated.name} (v${updated.version})`);
      refreshAll();
    } catch (err: any) {
      notify('err', err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleCreateCustomSkill = async () => {
    if (!newSkillName.trim() || !newSkillContent.trim()) return;
    setLoading(true);
    try {
      const created = await api.createSkill({
        name: newSkillName,
        description: 'Skill tùy chỉnh trên giao diện web',
        category: 'custom',
        mode: newSkillMode,
        content: newSkillContent,
      });
      setNewSkillOpen(false);
      setNewSkillName('');
      setNewSkillContent('');
      setActiveSkill(created);
      notify('ok', `Đã tạo skill ${created.name}`);
      refreshAll();
    } catch (err: any) {
      notify('err', err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleSaveSettings = async () => {
    setLoading(true);
    try {
      const payload: Record<string, string> = {
        gemini_text_model: settings.gemini_text_model || 'gemini-2.5-flash',
        gemini_tts_model: settings.gemini_tts_model || 'gemini-2.5-flash-preview-tts',
        gemini_image_model: settings.gemini_image_model || 'imagen-3.0-generate-002',
        default_voice: settings.default_voice || 'Kore',
        edge_tts_voice: settings.edge_tts_voice || 'vi-VN-HoaiMyNeural',
        duck_original_db: settings.duck_original_db || '-14',
      };
      if (apiKeyInput.trim()) {
        payload.gemini_api_key = apiKeyInput.trim();
      }
      await api.updateSettings(payload);
      setApiKeyInput('');
      notify('ok', 'Đã lưu cấu hình hệ thống.');
      refreshAll();
    } catch (err: any) {
      notify('err', err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleUploadCookies = async () => {
    if (!cookiesText.trim()) return;
    setLoading(true);
    try {
      await api.uploadCookies(cookiesText);
      setCookiesText('');
      notify('ok', 'Đã lưu cookies.txt để tải video cần đăng nhập.');
      refreshAll();
    } catch (err: any) {
      notify('err', err.message);
    } finally {
      setLoading(false);
    }
  };

  const externalSkills = skills.filter((s) => s.source_type === 'external');
  const filteredSkills = skills.filter((s) => skillFilter === 'all' || s.source_type === skillFilter);

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      {/* Header */}
      <header className="sticky top-0 z-30 border-b border-slate-800/80 bg-slate-950/90 backdrop-blur">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-6 py-4">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-sky-500 to-violet-600 shadow-lg shadow-sky-500/20">
              <Sparkles className="h-5 w-5 text-white" />
            </div>
            <div>
              <h1 className="text-lg font-bold tracking-tight text-white">Muse AI Video Studio</h1>
              <p className="text-xs text-slate-400">
                Dịch & Thuyết minh Trung→Việt · Làm Phim AI · Video Code (HyperFrames / Remotion)
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2 text-xs">
            <span
              className={`rounded-full px-2.5 py-1 border ${
                health?.ffmpeg_available
                  ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-300'
                  : 'border-rose-500/30 bg-rose-500/10 text-rose-300'
              }`}
            >
              FFmpeg: {health?.ffmpeg_available ? 'Sẵn sàng' : 'Thiếu'}
            </span>
            <span
              className={`rounded-full px-2.5 py-1 border ${
                health?.gemini_configured
                  ? 'border-sky-500/30 bg-sky-500/10 text-sky-300'
                  : 'border-amber-500/30 bg-amber-500/10 text-amber-300'
              }`}
            >
              Gemini API: {health?.gemini_configured ? 'Đã kết nối' : 'Chế độ Edge-TTS miễn phí'}
            </span>
            <span className="rounded-full border border-slate-700 bg-slate-900 px-2.5 py-1 text-slate-300">
              Skills: {health?.skills_count ?? skills.length}
            </span>
          </div>
        </div>

        {/* Navigation */}
        <nav className="mx-auto flex max-w-7xl gap-1 overflow-x-auto px-6 pb-3">
          {[
            { id: 'translate', label: 'Dịch Video Trung → Việt', icon: Languages },
            { id: 'studio', label: 'Làm Phim AI & Video Code', icon: Clapperboard },
            { id: 'jobs', label: `Hàng đợi & Thư viện (${jobs.length})`, icon: Layers },
            { id: 'skills', label: `Kho Skill (${skills.length})`, icon: Wrench },
            { id: 'settings', label: 'Cài đặt & Muse API', icon: SettingsIcon },
          ].map((item) => {
            const Icon = item.icon;
            const active = tab === item.id;
            return (
              <button
                key={item.id}
                id={`nav-${item.id}`}
                onClick={() => setTab(item.id as Tab)}
                className={`flex items-center gap-2 rounded-xl px-4 py-2 text-sm font-medium whitespace-nowrap transition ${
                  active
                    ? 'bg-sky-600 text-white shadow-sm shadow-sky-500/30'
                    : 'text-slate-400 hover:bg-slate-900 hover:text-slate-100'
                }`}
              >
                <Icon className="h-4 w-4" />
                {item.label}
              </button>
            );
          })}
        </nav>
      </header>

      {toast && (
        <div className="mx-auto max-w-7xl px-6 pt-4">
          <div
            className={`rounded-xl border px-4 py-3 text-sm ${
              toast.type === 'ok'
                ? 'border-emerald-500/40 bg-emerald-950/60 text-emerald-200'
                : 'border-rose-500/40 bg-rose-950/60 text-rose-200'
            }`}
          >
            {toast.text}
          </div>
        </div>
      )}

      <main className="mx-auto max-w-7xl p-6 space-y-6">
        {/* TAB 1: TRANSLATE */}
        {tab === 'translate' && (
          <div className="grid gap-6 lg:grid-cols-3">
            <div className="lg:col-span-2 rounded-2xl border border-slate-800 bg-slate-900/70 p-6 space-y-5">
              <div>
                <h2 className="text-lg font-semibold text-white">
                  Gắn link video Trung Quốc bất kỳ hoặc tải tệp lên
                </h2>
                <p className="text-sm text-slate-400 mt-1">
                  Hỗ trợ dán nguyên đoạn chia sẻ từ Douyin, Bilibili, Xiaohongshu, YouTube, TikTok... Hệ thống tự tách URL và xử lý trọn gói thành MP4 tiếng Việt.
                </p>
              </div>

              <div className="space-y-2">
                <label htmlFor="translate-url-input" className="text-xs font-medium text-slate-300">
                  Link video hoặc đoạn văn bản chia sẻ
                </label>
                <textarea
                  id="translate-url-input"
                  rows={3}
                  value={rawUrlText}
                  onChange={(e) => setRawUrlText(e.target.value)}
                  placeholder="Ví dụ: https://www.bilibili.com/video/BV1... hoặc dán đoạn copy từ Douyin..."
                  className="w-full rounded-xl border border-slate-700 bg-slate-950 px-4 py-3 text-sm text-white placeholder:text-slate-500 focus:border-sky-500 focus:outline-none"
                />
                <div className="flex flex-wrap items-center gap-3">
                  <button
                    id="analyze-url-btn"
                    onClick={handleAnalyzeUrl}
                    disabled={loading || !rawUrlText.trim()}
                    className="inline-flex items-center gap-2 rounded-xl border border-slate-700 bg-slate-800 hover:bg-slate-700 px-4 py-2 text-sm font-medium text-slate-200 disabled:opacity-50"
                  >
                    <Link2 className="h-4 w-4 text-sky-400" /> Phân tích link
                  </button>
                  <label className="inline-flex cursor-pointer items-center gap-2 rounded-xl border border-dashed border-slate-700 bg-slate-950 hover:border-sky-500 px-4 py-2 text-sm text-slate-300">
                    <FileUp className="h-4 w-4 text-violet-400" />
                    <span>{uploadFile ? uploadFile.name : 'Hoặc tải lên file MP4 có sẵn'}</span>
                    <input
                      type="file"
                      accept="video/*"
                      className="hidden"
                      onChange={(e) => setUploadFile(e.target.files?.[0] || null)}
                    />
                  </label>
                </div>
              </div>

              {analyzeResult && (
                <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-4 text-sm space-y-1">
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-white">
                      {analyzeResult.metadata?.title || analyzeResult.url}
                    </span>
                    <span className="rounded-full bg-sky-500/20 px-2.5 py-0.5 text-xs text-sky-300 uppercase">
                      {analyzeResult.platform}
                    </span>
                  </div>
                  {analyzeResult.metadata?.duration_sec ? (
                    <p className="text-xs text-slate-400">
                      Thời lượng: {Math.round(analyzeResult.metadata.duration_sec)}s · Kênh:{' '}
                      {analyzeResult.metadata.uploader || 'N/A'}
                    </p>
                  ) : null}
                  {analyzeResult.needs_auth && (
                    <p className="text-xs text-amber-300">
                      Nền tảng yêu cầu đăng nhập: hãy dán cookies.txt ở tab Cài đặt.
                    </p>
                  )}
                </div>
              )}

              <div className="flex items-center justify-between border-t border-slate-800 pt-4">
                <label className="flex items-center gap-2 text-sm text-slate-300 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={burnSubs}
                    onChange={(e) => setBurnSubs(e.target.checked)}
                    className="rounded border-slate-600 bg-slate-900"
                  />
                  Đốt phụ đề tiếng Việt lên video MP4
                </label>

                <button
                  id="translate-submit-btn"
                  onClick={handleCreateTranslate}
                  disabled={loading}
                  className="inline-flex items-center gap-2 rounded-xl bg-sky-600 hover:bg-sky-500 px-5 py-2.5 text-sm font-semibold text-white shadow-lg shadow-sky-600/20 disabled:opacity-50"
                >
                  <Play className="h-4 w-4" /> Bắt đầu Dịch & Thuyết minh
                </button>
              </div>
            </div>

            {/* Skill Picker Sidebar */}
            <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6 space-y-4">
              <h3 className="text-sm font-semibold text-white">Skill áp dụng cho luồng dịch</h3>
              <div className="space-y-2 max-h-80 overflow-y-auto pr-1">
                {skills
                  .filter((s) => s.mode === 'translate' || s.mode === 'all')
                  .map((s) => {
                    const checked = translateSkills.includes(s.slug);
                    return (
                      <label
                        key={s.id}
                        className={`flex items-start gap-2.5 rounded-xl border p-3 cursor-pointer transition ${
                          checked
                            ? 'border-sky-500/50 bg-sky-500/10'
                            : 'border-slate-800 bg-slate-950/60 hover:border-slate-700'
                        }`}
                      >
                        <input
                          type="checkbox"
                          checked={checked}
                          onChange={(e) => {
                            if (e.target.checked) setTranslateSkills((p) => [...p, s.slug]);
                            else setTranslateSkills((p) => p.filter((x) => x !== s.slug));
                          }}
                          className="mt-1"
                        />
                        <div>
                          <div className="text-xs font-semibold text-white">{s.name}</div>
                          <div className="text-[11px] text-slate-400 line-clamp-2">{s.description}</div>
                        </div>
                      </label>
                    );
                  })}
              </div>
            </div>
          </div>
        )}

        {/* TAB 2: STUDIO (AI FILM + CODE VIDEO) */}
        {tab === 'studio' && (
          <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6 space-y-6">
            <div className="flex flex-wrap items-center justify-between gap-4">
              <div>
                <h2 className="text-lg font-semibold text-white">
                  Sáng tạo Phim AI & Video Đồ Họa bằng Code từ Ý tưởng / Kịch bản
                </h2>
                <p className="text-sm text-slate-400 mt-1">
                  Chọn làm phim ngắn theo phân cảnh (AI storyboard + hình ảnh + giọng đọc MP4) hoặc dựng video motion bằng các skill GitHub đã tải về.
                </p>
              </div>
              <div className="inline-flex rounded-xl border border-slate-800 bg-slate-950 p-1">
                <button
                  onClick={() => setStudioMode('ai_film')}
                  className={`rounded-lg px-3 py-1.5 text-xs font-medium flex items-center gap-1.5 ${
                    studioMode === 'ai_film' ? 'bg-amber-600 text-white' : 'text-slate-400'
                  }`}
                >
                  <Clapperboard className="h-3.5 w-3.5" /> Phim ngắn AI (MP4)
                </button>
                <button
                  onClick={() => setStudioMode('code_video')}
                  className={`rounded-lg px-3 py-1.5 text-xs font-medium flex items-center gap-1.5 ${
                    studioMode === 'code_video' ? 'bg-violet-600 text-white' : 'text-slate-400'
                  }`}
                >
                  <Code2 className="h-3.5 w-3.5" /> Video Code (HyperFrames / Remotion)
                </button>
              </div>
            </div>

            <div className="grid gap-6 lg:grid-cols-3">
              <div className="lg:col-span-2 space-y-4">
                <label htmlFor="film-idea-input" className="text-xs font-medium text-slate-300">
                  Ý tưởng / Kịch bản của bạn
                </label>
                <textarea
                  id="film-idea-input"
                  rows={6}
                  value={ideaText}
                  onChange={(e) => setIdeaText(e.target.value)}
                  placeholder="Ví dụ: Một nhà thám hiểm bước vào thư viện cổ đại dưới đáy biển, nơi lưu giữ ký ức của những nền văn minh đã mất..."
                  className="w-full rounded-xl border border-slate-700 bg-slate-950 px-4 py-3 text-sm text-white placeholder:text-slate-500 focus:border-sky-500 focus:outline-none"
                />

                <div className="grid grid-cols-2 sm:grid-cols-3 gap-4">
                  <div>
                    <label className="text-xs text-slate-400">Khung hình</label>
                    <select
                      value={aspectRatio}
                      onChange={(e) => setAspectRatio(e.target.value as '16:9' | '9:16')}
                      className="mt-1 w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
                    >
                      <option value="16:9">Ngang 16:9 (YouTube)</option>
                      <option value="9:16">Dọc 9:16 (Reels/Shorts)</option>
                    </select>
                  </div>
                  {studioMode === 'ai_film' ? (
                    <div>
                      <label className="text-xs text-slate-400">Số phân cảnh</label>
                      <input
                        type="number"
                        min={2}
                        max={12}
                        value={numScenes}
                        onChange={(e) => setNumScenes(Number(e.target.value))}
                        className="mt-1 w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
                      />
                    </div>
                  ) : (
                    <div>
                      <label className="text-xs text-slate-400">Thời lượng (giây)</label>
                      <input
                        type="number"
                        min={5}
                        max={60}
                        value={durationSec}
                        onChange={(e) => setDurationSec(Number(e.target.value))}
                        className="mt-1 w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
                      />
                    </div>
                  )}
                </div>

                <div className="flex flex-wrap gap-3 pt-2">
                  {studioMode === 'ai_film' ? (
                    <>
                      <button
                        onClick={() => handleCreateStudioJob(false)}
                        disabled={loading}
                        className="rounded-xl border border-amber-500/40 bg-amber-500/10 hover:bg-amber-500/20 px-4 py-2.5 text-sm font-medium text-amber-200"
                      >
                        1. Lên kịch bản phân cảnh để duyệt
                      </button>
                      <button
                        id="film-render-now-btn"
                        onClick={() => handleCreateStudioJob(true)}
                        disabled={loading}
                        className="rounded-xl bg-amber-600 hover:bg-amber-500 px-5 py-2.5 text-sm font-semibold text-white"
                      >
                        2. Tự động làm phim MP4 hoàn chỉnh
                      </button>
                    </>
                  ) : (
                    <button
                      id="code-video-submit-btn"
                      onClick={() => handleCreateStudioJob(true)}
                      disabled={loading}
                      className="rounded-xl bg-violet-600 hover:bg-violet-500 px-5 py-2.5 text-sm font-semibold text-white"
                    >
                      Sinh Video Code theo Skill đã chọn
                    </button>
                  )}
                </div>
              </div>

              <div className="rounded-xl border border-slate-800 bg-slate-950/60 p-4 space-y-3">
                <h3 className="text-sm font-semibold text-white">
                  {studioMode === 'ai_film' ? 'Skill kịch bản & thuyết minh' : 'Chọn Skill dựng Video bằng Code (GitHub)'}
                </h3>
                {studioMode === 'ai_film' ? (
                  <div className="space-y-2">
                    {skills
                      .filter((s) => s.mode === 'ai_film' || s.mode === 'all' || s.slug === 'vietnamese-narration')
                      .map((s) => {
                        const checked = filmSkills.includes(s.slug);
                        return (
                          <label
                            key={s.id}
                            className={`flex items-start gap-2 rounded-lg border p-2.5 text-xs cursor-pointer ${
                              checked ? 'border-amber-500/50 bg-amber-500/10' : 'border-slate-800'
                            }`}
                          >
                            <input
                              type="checkbox"
                              checked={checked}
                              onChange={(e) => {
                                if (e.target.checked) setFilmSkills((p) => [...p, s.slug]);
                                else setFilmSkills((p) => p.filter((x) => x !== s.slug));
                              }}
                              className="mt-0.5"
                            />
                            <div>
                              <div className="font-semibold text-white">{s.name}</div>
                              <div className="text-slate-400 line-clamp-2">{s.description}</div>
                            </div>
                          </label>
                        );
                      })}
                  </div>
                ) : (
                  <div className="space-y-2 max-h-80 overflow-y-auto pr-1">
                    {externalSkills.map((s) => (
                      <label
                        key={s.id}
                        className={`flex items-start gap-2 rounded-lg border p-2.5 text-xs cursor-pointer ${
                          codeSkillSlug === s.slug ? 'border-violet-500/60 bg-violet-500/10' : 'border-slate-800'
                        }`}
                      >
                        <input
                          type="radio"
                          name="codeSkill"
                          checked={codeSkillSlug === s.slug}
                          onChange={() => setCodeSkillSlug(s.slug)}
                          className="mt-0.5"
                        />
                        <div>
                          <div className="font-semibold text-white">{s.name}</div>
                          <div className="text-slate-400 line-clamp-2">{s.description}</div>
                        </div>
                      </label>
                    ))}
                  </div>
                )}
              </div>
            </div>
          </div>
        )}

        {/* TAB 3: JOBS & LIBRARY */}
        {tab === 'jobs' && (
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-semibold text-white">Hàng đợi xử lý & Thư viện thành phẩm</h2>
              <button
                onClick={refreshAll}
                className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-xs text-slate-300 hover:bg-slate-800"
              >
                Làm mới
              </button>
            </div>
            {jobs.length === 0 ? (
              <div className="rounded-2xl border border-slate-800 bg-slate-900/50 p-12 text-center text-sm text-slate-400">
                Chưa có tác vụ nào. Hãy dán link video Trung Quốc hoặc tạo một đoạn phim AI mới!
              </div>
            ) : (
              <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
                {jobs.map((job) => (
                  <div
                    key={job.id}
                    onClick={() => setSelectedJobId(job.id)}
                    className="cursor-pointer rounded-2xl border border-slate-800 bg-slate-900/80 p-4 hover:border-sky-500/50 transition space-y-3"
                  >
                    <div className="flex items-center justify-between text-xs">
                      <span className="rounded-full bg-slate-800 px-2.5 py-0.5 text-slate-300 uppercase">
                        {job.mode}
                      </span>
                      <span
                        className={`font-medium ${
                          job.status === 'completed'
                            ? 'text-emerald-400'
                            : job.status === 'failed' || job.status === 'needs_auth'
                              ? 'text-rose-400'
                              : 'text-sky-400'
                        }`}
                      >
                        {job.status} · {job.progress}%
                      </span>
                    </div>
                    <h3 className="font-semibold text-white text-sm line-clamp-2">{job.title}</h3>
                    <p className="text-xs text-slate-400 line-clamp-1">{job.current_step}</p>
                    <div className="h-1.5 w-full rounded-full bg-slate-800 overflow-hidden">
                      <div
                        className={`h-full ${job.status === 'failed' ? 'bg-rose-500' : job.status === 'completed' ? 'bg-emerald-500' : 'bg-sky-500'}`}
                        style={{ width: `${job.progress}%` }}
                      />
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* TAB 4: SKILLS MANAGER */}
        {tab === 'skills' && (
          <div className="grid gap-6 lg:grid-cols-3">
            <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-4 space-y-4">
              <div className="flex items-center justify-between">
                <h2 className="text-sm font-semibold text-white">Danh sách Skill ({filteredSkills.length})</h2>
                <div className="flex gap-1.5">
                  <button
                    onClick={() => api.rescanSkills().then(() => refreshAll())}
                    title="Quét lại thư mục skills/"
                    className="rounded-lg border border-slate-700 bg-slate-800 p-1.5 text-slate-300 hover:text-white"
                  >
                    <FolderSync className="h-4 w-4" />
                  </button>
                  <button
                    onClick={() => setNewSkillOpen(true)}
                    className="rounded-lg bg-sky-600 hover:bg-sky-500 px-2.5 py-1.5 text-xs font-medium text-white flex items-center gap-1"
                  >
                    <Plus className="h-3.5 w-3.5" /> Tạo mới
                  </button>
                </div>
              </div>

              <div className="flex gap-1 text-xs">
                {(['all', 'external', 'default', 'custom'] as const).map((f) => (
                  <button
                    key={f}
                    onClick={() => setSkillFilter(f)}
                    className={`rounded-lg px-2.5 py-1 capitalize ${
                      skillFilter === f ? 'bg-sky-600 text-white' : 'bg-slate-950 text-slate-400'
                    }`}
                  >
                    {f}
                  </button>
                ))}
              </div>

              <div className="space-y-2 max-h-[540px] overflow-y-auto pr-1">
                {filteredSkills.map((s) => (
                  <button
                    key={s.id}
                    onClick={() => setActiveSkill(s)}
                    className={`w-full text-left rounded-xl border p-3 transition ${
                      activeSkill?.id === s.id
                        ? 'border-sky-500 bg-sky-500/10'
                        : 'border-slate-800 bg-slate-950/60 hover:border-slate-700'
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-xs font-semibold text-white truncate">{s.name}</span>
                      <span className="rounded bg-slate-800 px-1.5 py-0.5 text-[10px] text-slate-300">
                        {s.source_type}
                      </span>
                    </div>
                    <p className="mt-1 text-[11px] text-slate-400 line-clamp-2">{s.description}</p>
                  </button>
                ))}
              </div>
            </div>

            <div className="lg:col-span-2 rounded-2xl border border-slate-800 bg-slate-900/70 p-6">
              {newSkillOpen ? (
                <div className="space-y-4">
                  <h3 className="text-base font-semibold text-white">Tạo Skill mới</h3>
                  <input
                    value={newSkillName}
                    onChange={(e) => setNewSkillName(e.target.value)}
                    placeholder="Tên skill (vd: Dịch phim cổ trang)"
                    className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
                  />
                  <select
                    value={newSkillMode}
                    onChange={(e) => setNewSkillMode(e.target.value)}
                    className="rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
                  >
                    <option value="all">Áp dụng chung (all)</option>
                    <option value="translate">Dịch video (translate)</option>
                    <option value="ai_film">Phim ngắn AI (ai_film)</option>
                    <option value="code_video">Video Code (code_video)</option>
                  </select>
                  <textarea
                    rows={14}
                    value={newSkillContent}
                    onChange={(e) => setNewSkillContent(e.target.value)}
                    placeholder="Nhập nội dung SKILL.md..."
                    className="w-full rounded-xl border border-slate-700 bg-slate-950 p-3 font-mono text-xs text-slate-200"
                  />
                  <div className="flex gap-2">
                    <button
                      onClick={handleCreateCustomSkill}
                      className="rounded-xl bg-sky-600 px-4 py-2 text-sm font-medium text-white"
                    >
                      Lưu & Xuất bản
                    </button>
                    <button
                      onClick={() => setNewSkillOpen(false)}
                      className="rounded-xl border border-slate-700 px-4 py-2 text-sm text-slate-300"
                    >
                      Hủy
                    </button>
                  </div>
                </div>
              ) : activeSkill ? (
                <div className="space-y-4">
                  <div className="flex items-center justify-between">
                    <div>
                      <span className="text-xs text-sky-400">
                        {activeSkill.slug} · v{activeSkill.version} · {activeSkill.source_type}
                      </span>
                      <h3 className="text-base font-semibold text-white">{activeSkill.name}</h3>
                    </div>
                    <button
                      onClick={handleSaveSkillEdit}
                      disabled={loading}
                      className="rounded-xl bg-sky-600 hover:bg-sky-500 px-4 py-2 text-xs font-semibold text-white"
                    >
                      Lưu & Xuất bản phiên bản mới
                    </button>
                  </div>
                  {activeSkill.file_path && (
                    <p className="text-xs text-slate-500 font-mono truncate">{activeSkill.file_path}</p>
                  )}
                  <textarea
                    rows={18}
                    value={activeSkill.content}
                    onChange={(e) => setActiveSkill({ ...activeSkill, content: e.target.value })}
                    className="w-full rounded-xl border border-slate-700 bg-slate-950 p-4 font-mono text-xs text-slate-200"
                  />
                </div>
              ) : (
                <div className="flex h-full min-h-[300px] items-center justify-center text-sm text-slate-400">
                  Chọn một skill bên trái để xem hướng dẫn chi tiết hoặc chỉnh sửa.
                </div>
              )}
            </div>
          </div>
        )}

        {/* TAB 5: SETTINGS & MUSE API */}
        {tab === 'settings' && (
          <div className="grid gap-6 lg:grid-cols-2">
            <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6 space-y-4">
              <h2 className="text-base font-semibold text-white">Cấu hình Gemini API & Giọng đọc</h2>
              <div>
                <label className="text-xs text-slate-400">
                  GEMINI_API_KEY (hiện tại: {settings.gemini_api_key || 'chưa nhập'})
                </label>
                <input
                  type="password"
                  value={apiKeyInput}
                  onChange={(e) => setApiKeyInput(e.target.value)}
                  placeholder="Dán AIza... mới để cập nhật (để trống nếu giữ nguyên)"
                  className="mt-1 w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="text-xs text-slate-400">Model Text / Dịch</label>
                  <input
                    value={settings.gemini_text_model || ''}
                    onChange={(e) => setSettings({ ...settings, gemini_text_model: e.target.value })}
                    className="mt-1 w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
                  />
                </div>
                <div>
                  <label className="text-xs text-slate-400">Giọng Edge-TTS dự phòng</label>
                  <select
                    value={settings.edge_tts_voice || 'vi-VN-HoaiMyNeural'}
                    onChange={(e) => setSettings({ ...settings, edge_tts_voice: e.target.value })}
                    className="mt-1 w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
                  >
                    <option value="vi-VN-HoaiMyNeural">Nữ miền Bắc (HoaiMyNeural)</option>
                    <option value="vi-VN-NamMinhNeural">Nam (NamMinhNeural)</option>
                  </select>
                </div>
              </div>

              <button
                onClick={handleSaveSettings}
                disabled={loading}
                className="rounded-xl bg-sky-600 hover:bg-sky-500 px-5 py-2 text-sm font-semibold text-white"
              >
                Lưu cài đặt
              </button>

              <div className="border-t border-slate-800 pt-4 space-y-2">
                <h3 className="text-sm font-semibold text-white">
                  Cookies cho Douyin / Bilibili ({settings.cookies_file_exists === 'true' ? 'Đã có cookies.txt' : 'Chưa có'})
                </h3>
                <textarea
                  rows={4}
                  value={cookiesText}
                  onChange={(e) => setCookiesText(e.target.value)}
                  placeholder="Dán nội dung file cookies.txt định dạng Netscape nếu nguồn đòi đăng nhập..."
                  className="w-full rounded-xl border border-slate-700 bg-slate-950 p-3 font-mono text-xs text-slate-200"
                />
                <button
                  onClick={handleUploadCookies}
                  disabled={loading || !cookiesText.trim()}
                  className="rounded-xl border border-slate-700 bg-slate-800 hover:bg-slate-700 px-4 py-2 text-xs font-medium text-white disabled:opacity-50"
                >
                  Lưu cookies.txt
                </button>
              </div>
            </div>

            <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6 space-y-4">
              <h2 className="text-base font-semibold text-white flex items-center gap-2">
                <Bot className="h-5 w-5 text-sky-400" /> Kết nối cho Muse.ai chạy Local
              </h2>
              <p className="text-sm text-slate-300">
                Khi đưa toàn bộ thư mục dự án này cho <code className="text-sky-300">muse.ai</code>, nó có thể đọc file{' '}
                <code className="text-sky-300">AGENTS.md</code> để tự khởi động 1 lệnh và gọi trực tiếp Web UI hoặc các API sau:
              </p>
              <div className="rounded-xl border border-slate-800 bg-slate-950 p-4 font-mono text-xs text-slate-300 space-y-2">
                <div>GET  /api/health</div>
                <div>GET  /api/skills</div>
                <div>POST /api/sources/analyze</div>
                <div>POST /api/muse/submit</div>
                <div>GET  /api/jobs/{'{job_id}'}</div>
                <div>GET  /api/media/{'{job_id}'}/output.mp4</div>
                <div>GET  /openapi.json · /docs</div>
              </div>
              <pre className="rounded-xl border border-slate-800 bg-slate-950 p-4 text-xs text-sky-200 overflow-x-auto">
{`POST http://127.0.0.1:8000/api/muse/submit
{
  "mode": "translate",
  "url": "https://www.bilibili.com/video/BV1...",
  "skill_slugs": ["zh-vi-translation", "vietnamese-narration"]
}`}
              </pre>
            </div>
          </div>
        )}
      </main>

      {selectedJobId && (
        <JobDetailModal
          jobId={selectedJobId}
          onClose={() => setSelectedJobId(null)}
          onUpdated={refreshAll}
        />
      )}
    </div>
  );
}
