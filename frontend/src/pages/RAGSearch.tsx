import React, { useState, useCallback, useRef, useEffect } from 'react';
import axios from 'axios';
import { mockRAGResults } from '../mocks/ragSearch';

// ── API types ──────────────────────────────────────────────────────────────

interface MultimodalDocument {
  id: string;
  content: string;
  score: number;
  source: string;
  multimodal_context: string | null;
}

interface MultimodalResponse {
  documents: MultimodalDocument[];
  multimodal_summary: string | null;
  latency_ms: number;
  total: number;
}

interface UploadedFile {
  file: File;
  path: string;
  preview: string;
}

// ── Helpers ────────────────────────────────────────────────────────────────

const sourceColor: Record<string, string> = {
  es: 'bg-blue-100 text-blue-800',
  milvus: 'bg-green-100 text-green-800',
  neo4j: 'bg-purple-100 text-purple-800',
  image: 'bg-orange-100 text-orange-800',
  video: 'bg-pink-100 text-pink-800',
  text: 'bg-gray-100 text-gray-800',
};

const blobToBase64 = (blob: Blob): Promise<string> => {
  return new Promise((resolve) => {
    const reader = new FileReader();
    reader.onloadend = () => {
      const result = reader.result as string;
      resolve(result.split(',')[1]);
    };
    reader.readAsDataURL(blob);
  });
};

// ── Page ───────────────────────────────────────────────────────────────────

const RAGSearch: React.FC = () => {
  const [query, setQuery] = useState('');
  const [imageFiles, setImageFiles] = useState<UploadedFile[]>([]);
  const [videoFiles, setVideoFiles] = useState<UploadedFile[]>([]);
  const [topK, setTopK] = useState(10);
  const [enhance, setEnhance] = useState(true);
  const [results, setResults] = useState<MultimodalResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [lastEnhance, setLastEnhance] = useState(true);
  const [isRecording, setIsRecording] = useState(false);
  const [audioBlob, setAudioBlob] = useState<Blob | null>(null);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<Blob[]>([]);

  // Demo mode: ?mock=true in URL or persisted in localStorage
  const [mockMode, setMockMode] = useState(() => {
    const params = new URLSearchParams(window.location.search);
    if (params.get('mock') === 'true') return true;
    return localStorage.getItem('ehs_mock') === 'true';
  });
  useEffect(() => {
    localStorage.setItem('ehs_mock', mockMode ? 'true' : 'false');
  }, [mockMode]);

  // ── Cleanup on unmount ─────────────────────────────────────────────────

  useEffect(() => {
    return () => {
      imageFiles.forEach(f => { if (f.preview) URL.revokeObjectURL(f.preview); });
    };
  }, [imageFiles]);

  useEffect(() => {
    return () => {
      if (mediaRecorderRef.current?.state === 'recording') {
        mediaRecorderRef.current.stop();
      }
    };
  }, []);

  // ── File handlers ────────────────────────────────────────────────────

  const handleImageUpload = useCallback((e: React.ChangeEvent<HTMLInputElement>) => {
    const files = e.target.files;
    if (!files) return;
    const newFiles: UploadedFile[] = Array.from(files).map(f => ({
      file: f,
      path: `/uploads/${f.name}`,
      preview: URL.createObjectURL(f),
    }));
    setImageFiles(prev => [...prev, ...newFiles]);
    e.target.value = '';
  }, []);

  const handleVideoUpload = useCallback((e: React.ChangeEvent<HTMLInputElement>) => {
    const files = e.target.files;
    if (!files) return;
    const newFiles: UploadedFile[] = Array.from(files).map(f => ({
      file: f,
      path: `/uploads/${f.name}`,
      preview: '',
    }));
    setVideoFiles(prev => [...prev, ...newFiles]);
    e.target.value = '';
  }, []);

  const removeImage = useCallback((index: number) => {
    setImageFiles(prev => {
      URL.revokeObjectURL(prev[index].preview);
      return prev.filter((_, i) => i !== index);
    });
  }, []);

  const removeVideo = useCallback((index: number) => {
    setVideoFiles(prev => prev.filter((_, i) => i !== index));
  }, []);

  // ── Audio recording ────────────────────────────────────────────────

  const startRecording = useCallback(async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const mediaRecorder = new MediaRecorder(stream);
      mediaRecorderRef.current = mediaRecorder;
      chunksRef.current = [];

      mediaRecorder.ondataavailable = (e) => {
        if (e.data.size > 0) {
          chunksRef.current.push(e.data);
        }
      };

      mediaRecorder.onstop = () => {
        const blob = new Blob(chunksRef.current, { type: 'audio/wav' });
        setAudioBlob(blob);
        stream.getTracks().forEach((t) => t.stop());
      };

      mediaRecorder.start();
      setIsRecording(true);
    } catch (err) {
      setError('无法访问麦克风：' + (err as Error).message);
    }
  }, []);

  const stopRecording = useCallback(() => {
    mediaRecorderRef.current?.stop();
    setIsRecording(false);
  }, []);

  const clearAudio = useCallback(() => {
    setAudioBlob(null);
  }, []);

  // ── Search ───────────────────────────────────────────────────────────

  const handleSearch = useCallback(async (e: React.FormEvent) => {
    e.preventDefault();
    if (!query.trim() && imageFiles.length === 0 && videoFiles.length === 0 && !audioBlob) {
      setError('请输入查询文本或上传文件');
      return;
    }
    setLoading(true);
    setError('');
    setResults(null);
    setLastEnhance(enhance);

    // ── Mock mode: return demo data without backend ──
    if (mockMode) {
      await new Promise(r => setTimeout(r, 800));
      setResults(mockRAGResults as unknown as MultimodalResponse);
      setLoading(false);
      return;
    }

    try {
      // Convert images to base64
      const imageBase64s: string[] = [];
      for (const f of imageFiles) {
        imageBase64s.push(await blobToBase64(f.file));
      }

      // Convert videos to base64
      const videoBase64s: string[] = [];
      for (const f of videoFiles) {
        videoBase64s.push(await blobToBase64(f.file));
      }

      let audioBase64: string | undefined;
      if (audioBlob) {
        audioBase64 = await blobToBase64(audioBlob);
      }

      const response = await axios.post('/api/rag/retrieve_multimodal', {
        query: query.trim(),
        image_base64s: imageBase64s,
        video_base64s: videoBase64s,
        audio_base64: audioBase64,
        top_k: topK,
        enhance_with_multimodal: enhance,
      });
      setResults(response.data);
    } catch (err: any) {
      const detail = err.response?.data?.detail
        ? JSON.stringify(err.response.data.detail, null, 2)
        : (err as Error).message;
      setError('检索失败：' + detail);
    } finally {
      setLoading(false);
    }
  }, [query, imageFiles, videoFiles, audioBlob, topK, enhance, mockMode]);

  // ── Loading state ────────────────────────────────────────────────────

  if (loading) {
    return (
      <div className="max-w-4xl mx-auto">
        <div className="flex items-center gap-3 mb-4">
          <h2 className="text-2xl font-bold">GraphRAG 多模态检索</h2>
          {mockMode && (
            <span className="px-2 py-0.5 bg-amber-100 text-amber-800 rounded text-xs font-medium border border-amber-200">
              演示模式
            </span>
          )}
        </div>
        <div className="flex items-center justify-center py-20">
          <div className="text-center">
            <div className="animate-spin rounded-full h-10 w-10 border-4 border-blue-500 border-t-transparent mx-auto mb-3" />
            <p className="text-gray-500 text-sm">正在处理多模态数据并检索...</p>
          </div>
        </div>
      </div>
    );
  }

  // ── Main render ──────────────────────────────────────────────────────

  return (
    <div className="max-w-4xl mx-auto">
      <div className="flex items-center gap-3 mb-1">
        <h2 className="text-2xl font-bold">GraphRAG 多模态检索</h2>
        {mockMode && (
          <span className="px-2 py-0.5 bg-amber-100 text-amber-800 rounded text-xs font-medium border border-amber-200">
            演示模式
          </span>
        )}
      </div>
      <p className="text-gray-500 text-sm mb-6">支持文本、图片、视频、语音的智能检索</p>

      {error && (
        <div className="bg-red-100 border border-red-400 text-red-700 px-4 py-3 rounded-lg mb-6 flex items-center justify-between">
          <span>{error}</span>
          <button onClick={() => setError('')} className="text-sm underline ml-4">关闭</button>
        </div>
      )}

      {/* Input Form */}
      <form onSubmit={handleSearch} className="bg-white rounded-xl shadow border border-gray-200 p-6 mb-6">
        {/* Text query */}
        <div className="mb-4">
          <label className="block text-sm font-medium text-gray-700 mb-1">查询文本</label>
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="输入查询问题，如：仓库火灾如何处理..."
            className="w-full p-3 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
        </div>

        {/* File uploads row */}
        <div className="grid grid-cols-2 gap-4 mb-4">
          {/* Image upload */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">上传图片</label>
            <label className="flex items-center justify-center w-full h-24 border-2 border-dashed border-gray-300 rounded-lg cursor-pointer hover:border-blue-400 hover:bg-blue-50 transition-colors">
              <div className="text-center">
                <svg className="mx-auto h-6 w-6 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z" />
                </svg>
                <span className="text-xs text-gray-500 mt-1">点击或拖拽上传图片</span>
              </div>
              <input
                type="file"
                accept="image/*"
                multiple
                onChange={handleImageUpload}
                className="hidden"
              />
            </label>
          </div>

          {/* Video upload */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">上传视频</label>
            <label className="flex items-center justify-center w-full h-24 border-2 border-dashed border-gray-300 rounded-lg cursor-pointer hover:border-blue-400 hover:bg-blue-50 transition-colors">
              <div className="text-center">
                <svg className="mx-auto h-6 w-6 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 10l4.553-2.276A1 1 0 0121 8.618v6.764a1 1 0 01-1.447.894L15 14M5 18h8a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v8a2 2 0 002 2z" />
                </svg>
                <span className="text-xs text-gray-500 mt-1">点击或拖拽上传视频</span>
              </div>
              <input
                type="file"
                accept="video/*"
                multiple
                onChange={handleVideoUpload}
                className="hidden"
              />
            </label>
          </div>
        </div>

        {/* Audio recording */}
        <div className="mb-4">
          <label className="block text-sm font-medium text-gray-700 mb-1">语音输入</label>
          <div className="flex items-center gap-3">
            {!isRecording ? (
              <button
                type="button"
                onClick={startRecording}
                className="px-4 py-2 bg-red-500 text-white rounded-lg text-sm hover:bg-red-600 transition-colors flex items-center gap-2"
              >
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 11a7 7 0 01-7 7m0 0a7 7 0 01-7-7m7 7v4m0 0H8m4 0h4m-4-8a3 3 0 01-3-3V5a3 3 0 116 0v6a3 3 0 01-3 3z" />
                </svg>
                开始录音
              </button>
            ) : (
              <button
                type="button"
                onClick={stopRecording}
                className="px-4 py-2 bg-gray-500 text-white rounded-lg text-sm hover:bg-gray-600 transition-colors flex items-center gap-2 animate-pulse"
              >
                <svg className="w-4 h-4" fill="currentColor" viewBox="0 0 24 24">
                  <rect x="6" y="6" width="12" height="12" rx="2" />
                </svg>
                停止录音
              </button>
            )}
            {audioBlob && (
              <div className="flex items-center gap-2 text-xs text-green-600 bg-green-50 px-3 py-1.5 rounded-lg border border-green-200">
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
                已录制 {Math.round(audioBlob.size / 1024)}KB
                <button
                  type="button"
                  onClick={clearAudio}
                  className="ml-2 text-red-400 hover:text-red-600 underline"
                >
                  清除
                </button>
              </div>
            )}
          </div>
        </div>

        {/* File previews */}
        {imageFiles.length > 0 && (
          <div className="mb-4">
            <label className="block text-sm font-medium text-gray-700 mb-2">已选图片 ({imageFiles.length})</label>
            <div className="flex flex-wrap gap-2">
              {imageFiles.map((f, i) => (
                <div key={i} className="relative group">
                  <img
                    src={f.preview}
                    alt={f.file.name}
                    className="w-16 h-16 object-cover rounded-lg border border-gray-200"
                  />
                  <button
                    type="button"
                    onClick={() => removeImage(i)}
                    className="absolute -top-1.5 -right-1.5 w-5 h-5 bg-red-500 text-white rounded-full text-xs flex items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity shadow"
                  >
                    x
                  </button>
                </div>
              ))}
            </div>
          </div>
        )}

        {videoFiles.length > 0 && (
          <div className="mb-4">
            <label className="block text-sm font-medium text-gray-700 mb-2">已选视频 ({videoFiles.length})</label>
            <div className="flex flex-wrap gap-2">
              {videoFiles.map((f, i) => (
                <div key={i} className="relative group flex items-center gap-2 bg-gray-50 rounded-lg px-3 py-2 border border-gray-200">
                  <svg className="w-4 h-4 text-pink-500 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 10l4.553-2.276A1 1 0 0121 8.618v6.764a1 1 0 01-1.447.894L15 14M5 18h8a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v8a2 2 0 002 2z" />
                  </svg>
                  <span className="text-xs text-gray-700 truncate max-w-[160px]">{f.file.name}</span>
                  <button
                    type="button"
                    onClick={() => removeVideo(i)}
                    className="w-5 h-5 bg-red-500 text-white rounded-full text-xs flex items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity shadow shrink-0"
                  >
                    x
                  </button>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Options row */}
        <div className="flex items-center gap-6 mb-4">
          <div className="flex items-center gap-2">
            <label className="text-sm font-medium text-gray-700">Top K</label>
            <input
              type="number"
              min={1}
              max={100}
              value={topK}
              onChange={(e) => setTopK(parseInt(e.target.value) || 10)}
              className="w-20 p-2 border border-gray-300 rounded-lg text-center focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>
          <label className="flex items-center gap-2 cursor-pointer">
            <input
              type="checkbox"
              checked={enhance}
              onChange={(e) => setEnhance(e.target.checked)}
              className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
            />
            <span className="text-sm text-gray-700">启用多模态增强</span>
          </label>
          <label className="flex items-center gap-2 cursor-pointer ml-auto">
            <input
              type="checkbox"
              checked={mockMode}
              onChange={(e) => setMockMode(e.target.checked)}
              className="rounded border-gray-300 text-amber-600 focus:ring-amber-500"
            />
            <span className="text-sm text-amber-700 font-medium">演示模式</span>
          </label>
        </div>

        {/* Submit */}
        <button
          type="submit"
          className="px-6 py-2.5 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed font-medium transition-colors"
          disabled={loading}
        >
          检索
        </button>
      </form>

      {/* Results */}
      {results && (
        <div className="space-y-6">
          {/* Summary stats */}
          <div className="grid grid-cols-3 gap-4">
            <SummaryCard label="检索耗时" value={`${results.latency_ms} ms`} icon="⏱️" />
            <SummaryCard label="结果总数" value={results.total.toString()} icon="📄" />
            <SummaryCard label="多模态增强" value={lastEnhance ? '已启用' : '未启用'} icon={lastEnhance ? '✅' : '⬜'} />
          </div>

          {/* Multimodal summary */}
          {results.multimodal_summary && (
            <div className="bg-gradient-to-r from-blue-50 to-indigo-50 border border-blue-200 rounded-xl p-5">
              <h3 className="text-sm font-semibold text-blue-700 mb-2 flex items-center gap-2">
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
                多模态摘要
              </h3>
              <p className="text-gray-700 text-sm leading-relaxed">{results.multimodal_summary}</p>
            </div>
          )}

          {/* Document cards */}
          {results.documents.length > 0 && (
            <div>
              <h3 className="text-base font-semibold text-gray-700 mb-3">检索文档</h3>
              <div className="space-y-3">
                {(() => {
                  const maxScore = Math.max(...results.documents.map(d => d.score), 1);
                  return results.documents.map((doc, index) => (
                    <div key={doc.id} className="bg-white p-4 rounded-lg shadow border border-gray-100 hover:shadow-md transition-shadow">
                      <div className="flex justify-between items-start mb-2">
                        <div className="flex items-center gap-2">
                          <span className="text-sm text-gray-400">#{index + 1}</span>
                          <span className={`px-2 py-0.5 rounded text-xs font-medium ${sourceColor[doc.source] || sourceColor.text}`}>
                            {doc.source}
                          </span>
                        </div>
                        <span className="text-sm font-mono text-gray-500">
                          相关度: {((doc.score / maxScore) * 100).toFixed(1)}%
                        </span>
                      </div>
                      <p className="text-gray-800 text-sm leading-relaxed">{doc.content}</p>
                      {doc.multimodal_context && (
                        <div className="mt-2 pt-2 border-t border-gray-100">
                          <p className="text-xs text-gray-500">
                            <span className="font-medium text-blue-600">多模态上下文: </span>
                            {doc.multimodal_context}
                          </p>
                        </div>
                      )}
                  </div>
                ));
              })()}
              </div>
            </div>
          )}

          {results.documents.length === 0 && (
            <div className="bg-white rounded-xl shadow border border-gray-200 p-12 text-center">
              <div className="text-4xl mb-3">🔍</div>
              <h3 className="text-lg font-medium text-gray-700 mb-1">未找到相关结果</h3>
              <p className="text-gray-500 text-sm">尝试调整查询条件或上传不同的文件</p>
            </div>
          )}
        </div>
      )}

      {/* No results yet - initial state */}
      {!results && !loading && (
        <div className="bg-white rounded-xl shadow border border-gray-200 p-12 text-center">
          <div className="text-4xl mb-3">🔍</div>
          <h3 className="text-lg font-medium text-gray-700 mb-1">输入查询开始检索</h3>
          <p className="text-gray-500 text-sm">支持文本、图片、视频、语音多模态输入</p>
        </div>
      )}
    </div>
  );
};

// ── Sub-components ─────────────────────────────────────────────────────────

const SummaryCard: React.FC<{ label: string; value: string; icon: string }> = ({ label, value, icon }) => (
  <div className="bg-white rounded-xl border border-gray-200 p-4 shadow-sm hover:shadow-md transition-shadow">
    <div className="flex items-center justify-between mb-2">
      <span className="text-xs text-gray-500">{label}</span>
      <span className="text-lg">{icon}</span>
    </div>
    <div className="text-2xl font-bold text-gray-800">{value}</div>
  </div>
);

export default RAGSearch;
