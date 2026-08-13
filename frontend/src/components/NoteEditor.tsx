import { useState, useCallback } from 'react';
import { Save, X, Edit3, Loader2 } from 'lucide-react';
import { questionBankApi } from '../api/questionBank';

interface NoteEditorProps {
  questionBankId: number;
  initialNote: string | null;
  onSaved?: (note: string | null) => void;
}

/**
 * 笔记编辑组件
 * 支持查看、编辑、保存、删除笔记
 */
export default function NoteEditor({ questionBankId, initialNote, onSaved }: NoteEditorProps) {
  const [isEditing, setIsEditing] = useState(false);
  const [note, setNote] = useState(initialNote || '');
  const [saving, setSaving] = useState(false);

  const handleSave = useCallback(async () => {
    setSaving(true);
    try {
      const trimmed = note.trim();
      if (trimmed) {
        await questionBankApi.updateNote(questionBankId, trimmed);
      } else {
        await questionBankApi.deleteNote(questionBankId);
      }
      setIsEditing(false);
      onSaved?.(trimmed || null);
    } catch (err) {
      console.error('保存笔记失败:', err);
    } finally {
      setSaving(false);
    }
  }, [questionBankId, note, onSaved]);

  const handleCancel = useCallback(() => {
    setNote(initialNote || '');
    setIsEditing(false);
  }, [initialNote]);

  if (!isEditing) {
    return (
      <div className="group relative">
        {initialNote ? (
          <div className="text-sm text-slate-600 bg-slate-50 rounded-lg p-3 border border-slate-200">
            <p className="whitespace-pre-wrap">{initialNote}</p>
            <button
              onClick={() => setIsEditing(true)}
              className="mt-2 inline-flex items-center gap-1 text-xs text-primary-500 hover:text-primary-600 opacity-0 group-hover:opacity-100 transition-opacity"
            >
              <Edit3 className="w-3 h-3" />
              编辑笔记
            </button>
          </div>
        ) : (
          <button
            onClick={() => setIsEditing(true)}
            className="w-full text-sm text-slate-400 hover:text-primary-500 hover:bg-slate-50 rounded-lg p-3 border border-dashed border-slate-200 transition-colors text-left"
          >
            <Edit3 className="w-4 h-4 inline mr-1.5" />
            添加笔记...
          </button>
        )}
      </div>
    );
  }

  return (
    <div className="space-y-2">
      <textarea
        value={note}
        onChange={(e) => setNote(e.target.value)}
        placeholder="记录你的学习笔记、思路整理..."
        className="w-full min-h-[100px] text-sm p-3 border border-slate-200 rounded-lg resize-y focus:outline-none focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500"
        maxLength={10000}
      />
      <div className="flex items-center justify-between">
        <span className="text-xs text-slate-400">{note.length}/10000</span>
        <div className="flex gap-2">
          <button
            onClick={handleCancel}
            className="inline-flex items-center gap-1 px-3 py-1.5 text-sm text-slate-500 hover:text-slate-700 rounded-lg hover:bg-slate-100 transition-colors"
          >
            <X className="w-4 h-4" />
            取消
          </button>
          <button
            onClick={handleSave}
            disabled={saving}
            className="inline-flex items-center gap-1 px-3 py-1.5 text-sm text-white bg-primary-500 hover:bg-primary-600 rounded-lg transition-colors disabled:opacity-50"
          >
            {saving ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <Save className="w-4 h-4" />
            )}
            保存
          </button>
        </div>
      </div>
    </div>
  );
}