import { useState, useEffect, useCallback } from 'react';
import {
  X, Plus, Trash2, Merge, Edit3, Check, Loader2, Tag, AlertCircle,
} from 'lucide-react';
import { questionBankApi } from '../api/questionBank';
import type { QuestionBankTag } from '../types/questionBank';

interface TagManageModalProps {
  onClose: () => void;
}

/**
 * 标签管理弹窗
 * 展示用户标签列表，支持创建、重命名、合并、删除
 */
export default function TagManageModal({ onClose }: TagManageModalProps) {
  const [tags, setTags] = useState<QuestionBankTag[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  // 创建标签
  const [showCreate, setShowCreate] = useState(false);
  const [newTagName, setNewTagName] = useState('');
  const [creating, setCreating] = useState(false);

  // 重命名
  const [renamingId, setRenamingId] = useState<number | null>(null);
  const [renameValue, setRenameValue] = useState('');

  // 合并
  const [mergeSourceId, setMergeSourceId] = useState<number | null>(null);
  const [mergeTargetId, setMergeTargetId] = useState<number | null>(null);
  const [showMerge, setShowMerge] = useState(false);
  const [merging, setMerging] = useState(false);

  const loadTags = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const data = await questionBankApi.listTags();
      setTags(data);
    } catch (err: any) {
      setError(err.message || '加载标签失败');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadTags();
  }, [loadTags]);

  const handleCreate = async () => {
    const name = newTagName.trim();
    if (!name) return;
    setCreating(true);
    try {
      await questionBankApi.createTag(name);
      setNewTagName('');
      setShowCreate(false);
      await loadTags();
    } catch (err: any) {
      setError(err.message || '创建标签失败');
    } finally {
      setCreating(false);
    }
  };

  const handleRename = async (id: number) => {
    const name = renameValue.trim();
    if (!name) return;
    try {
      await questionBankApi.renameTag(id, name);
      setRenamingId(null);
      setRenameValue('');
      await loadTags();
    } catch (err: any) {
      setError(err.message || '重命名失败');
    }
  };

  const handleDelete = async (id: number) => {
    if (!confirm('确定删除此标签？已标记该标签的题目将同步移除该标签。')) return;
    try {
      await questionBankApi.deleteTag(id);
      await loadTags();
    } catch (err: any) {
      setError(err.message || '删除失败');
    }
  };

  const handleMerge = async () => {
    if (mergeSourceId == null || mergeTargetId == null || mergeSourceId === mergeTargetId) return;
    setMerging(true);
    try {
      await questionBankApi.mergeTags({ sourceTagId: mergeSourceId, targetTagId: mergeTargetId });
      setShowMerge(false);
      setMergeSourceId(null);
      setMergeTargetId(null);
      await loadTags();
    } catch (err: any) {
      setError(err.message || '合并失败');
    } finally {
      setMerging(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/30">
      <div className="bg-white dark:bg-slate-800 rounded-xl shadow-xl border border-slate-200 dark:border-slate-700 w-full max-w-lg max-h-[80vh] flex flex-col">
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-slate-100 dark:border-slate-700">
          <h2 className="text-lg font-semibold text-slate-900 dark:text-white flex items-center gap-2">
            <Tag className="w-5 h-5" />
            标签管理
          </h2>
          <button onClick={onClose} className="p-1 text-slate-400 hover:text-slate-600 rounded-lg hover:bg-slate-100">
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Body */}
        <div className="flex-1 overflow-y-auto p-6">
          {error && (
            <div className="flex items-center gap-2 p-3 mb-4 text-sm text-red-600 bg-red-50 rounded-lg">
              <AlertCircle className="w-4 h-4 shrink-0" />
              {error}
            </div>
          )}

          {loading ? (
            <div className="flex justify-center py-8">
              <Loader2 className="w-6 h-6 text-primary-500 animate-spin" />
            </div>
          ) : tags.length === 0 ? (
            <div className="text-center py-8 text-slate-400">
              <Tag className="w-8 h-8 mx-auto mb-2 opacity-50" />
              <p className="text-sm">暂无标签</p>
            </div>
          ) : (
            <div className="space-y-2">
              {tags.map((tag) => (
                <div
                  key={tag.id}
                  className="flex items-center justify-between px-3 py-2.5 rounded-lg bg-slate-50 dark:bg-slate-700/50 border border-slate-100 dark:border-slate-600"
                >
                  {renamingId === tag.id ? (
                    <div className="flex items-center gap-2 flex-1 mr-2">
                      <input
                        value={renameValue}
                        onChange={(e) => setRenameValue(e.target.value)}
                        className="flex-1 text-sm px-2 py-1 border border-slate-200 rounded focus:outline-none focus:ring-2 focus:ring-primary-500/20"
                        autoFocus
                        onKeyDown={(e) => e.key === 'Enter' && handleRename(tag.id)}
                      />
                      <button
                        onClick={() => handleRename(tag.id)}
                        className="p-1 text-primary-500 hover:text-primary-600"
                      >
                        <Check className="w-4 h-4" />
                      </button>
                      <button
                        onClick={() => setRenamingId(null)}
                        className="p-1 text-slate-400 hover:text-slate-600"
                      >
                        <X className="w-4 h-4" />
                      </button>
                    </div>
                  ) : (
                    <>
                      <div className="flex items-center gap-2">
                        <span className="text-sm font-medium text-slate-700 dark:text-slate-300">
                          {tag.name}
                        </span>
                        {tag.isPreset && (
                          <span className="text-xs text-slate-400 bg-slate-200 dark:bg-slate-600 px-1.5 py-0.5 rounded">
                            预设
                          </span>
                        )}
                        <span className="text-xs text-slate-400">{tag.questionCount} 题</span>
                      </div>
                      <div className="flex items-center gap-1">
                        {!tag.isPreset && (
                          <>
                            <button
                              onClick={() => { setRenamingId(tag.id); setRenameValue(tag.name); }}
                              className="p-1.5 text-slate-400 hover:text-primary-500 rounded-lg hover:bg-slate-100"
                              title="重命名"
                            >
                              <Edit3 className="w-3.5 h-3.5" />
                            </button>
                            <button
                              onClick={() => handleDelete(tag.id)}
                              className="p-1.5 text-slate-400 hover:text-red-500 rounded-lg hover:bg-slate-100"
                              title="删除"
                            >
                              <Trash2 className="w-3.5 h-3.5" />
                            </button>
                          </>
                        )}
                      </div>
                    </>
                  )}
                </div>
              ))}
            </div>
          )}

          {/* 合并标签 */}
          {showMerge && (
            <div className="mt-4 p-4 bg-slate-50 dark:bg-slate-700/50 rounded-lg border border-slate-200 dark:border-slate-600">
              <h3 className="text-sm font-medium text-slate-700 dark:text-slate-300 mb-3 flex items-center gap-1.5">
                <Merge className="w-4 h-4" />
                合并标签
              </h3>
              <div className="space-y-2">
                <select
                  value={mergeSourceId ?? ''}
                  onChange={(e) => setMergeSourceId(Number(e.target.value))}
                  className="w-full text-sm px-3 py-2 border border-slate-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500/20"
                >
                  <option value="">选择源标签</option>
                  {tags.filter(t => t.id !== mergeTargetId).map(t => (
                    <option key={t.id} value={t.id}>{t.name}</option>
                  ))}
                </select>
                <select
                  value={mergeTargetId ?? ''}
                  onChange={(e) => setMergeTargetId(Number(e.target.value))}
                  className="w-full text-sm px-3 py-2 border border-slate-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500/20"
                >
                  <option value="">选择目标标签</option>
                  {tags.filter(t => t.id !== mergeSourceId).map(t => (
                    <option key={t.id} value={t.id}>{t.name}</option>
                  ))}
                </select>
                <div className="flex gap-2">
                  <button
                    onClick={handleMerge}
                    disabled={merging || mergeSourceId == null || mergeTargetId == null}
                    className="flex-1 px-3 py-1.5 text-sm text-white bg-primary-500 hover:bg-primary-600 rounded-lg disabled:opacity-50"
                  >
                    {merging ? <Loader2 className="w-4 h-4 animate-spin inline" /> : null}
                    合并
                  </button>
                  <button
                    onClick={() => setShowMerge(false)}
                    className="px-3 py-1.5 text-sm text-slate-500 hover:text-slate-700 rounded-lg hover:bg-slate-100"
                  >
                    取消
                  </button>
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="flex items-center justify-between px-6 py-4 border-t border-slate-100 dark:border-slate-700">
          {showCreate ? (
            <div className="flex items-center gap-2 flex-1">
              <input
                value={newTagName}
                onChange={(e) => setNewTagName(e.target.value)}
                placeholder="输入标签名称..."
                className="flex-1 text-sm px-3 py-1.5 border border-slate-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500/20"
                autoFocus
                maxLength={64}
                onKeyDown={(e) => e.key === 'Enter' && handleCreate()}
              />
              <button
                onClick={handleCreate}
                disabled={creating || !newTagName.trim()}
                className="px-3 py-1.5 text-sm text-white bg-primary-500 hover:bg-primary-600 rounded-lg disabled:opacity-50"
              >
                {creating ? <Loader2 className="w-4 h-4 animate-spin" /> : '确定'}
              </button>
              <button
                onClick={() => setShowCreate(false)}
                className="px-3 py-1.5 text-sm text-slate-500 hover:text-slate-700 rounded-lg hover:bg-slate-100"
              >
                取消
              </button>
            </div>
          ) : (
            <>
              <button
                onClick={() => setShowCreate(true)}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 text-sm text-primary-500 hover:text-primary-600 rounded-lg hover:bg-primary-50"
              >
                <Plus className="w-4 h-4" />
                创建标签
              </button>
              <button
                onClick={() => setShowMerge(true)}
                disabled={tags.length < 2}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 text-sm text-slate-500 hover:text-slate-700 rounded-lg hover:bg-slate-100 disabled:opacity-50"
              >
                <Merge className="w-4 h-4" />
                合并标签
              </button>
            </>
          )}
        </div>
      </div>
    </div>
  );
}