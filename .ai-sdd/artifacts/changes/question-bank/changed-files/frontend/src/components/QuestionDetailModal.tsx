import { useState, useEffect } from 'react';
import { X, Tag, Calendar, Clock, ArrowLeft, Loader2 } from 'lucide-react';
import { questionBankApi } from '../api/questionBank';
import type { QuestionBankDetail } from '../types/questionBank';
import NoteEditor from './NoteEditor';

interface QuestionDetailModalProps {
  questionId: number;
  onClose: () => void;
}

/**
 * 题目详情弹窗
 * 展示题目完整信息，含笔记编辑、标签管理
 */
export default function QuestionDetailModal({ questionId, onClose }: QuestionDetailModalProps) {
  const [detail, setDetail] = useState<QuestionBankDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    setLoading(true);
    setError('');
    questionBankApi.getQuestionDetail(questionId)
      .then(setDetail)
      .catch((err) => setError(err.message || '加载失败'))
      .finally(() => setLoading(false));
  }, [questionId]);

  const formatDate = (dateStr: string) => {
    const d = new Date(dateStr);
    return d.toLocaleDateString('zh-CN', {
      year: 'numeric',
      month: '2-digit',
      day: '2-digit',
      hour: '2-digit',
      minute: '2-digit',
    });
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center py-12">
        <Loader2 className="w-6 h-6 text-primary-500 animate-spin" />
      </div>
    );
  }

  if (error || !detail) {
    return (
      <div className="p-6 text-center">
        <p className="text-red-500 mb-4">{error || '数据不存在'}</p>
        <button onClick={onClose} className="text-primary-500 hover:text-primary-600">
          返回
        </button>
      </div>
    );
  }

  return (
    <div className="bg-white dark:bg-slate-800 rounded-xl border border-slate-200 dark:border-slate-700">
      {/* Header */}
      <div className="flex items-center justify-between px-6 py-4 border-b border-slate-100 dark:border-slate-700">
        <div className="flex items-center gap-3">
          <button onClick={onClose} className="p-1 text-slate-400 hover:text-slate-600 rounded-lg hover:bg-slate-100">
            <ArrowLeft className="w-5 h-5" />
          </button>
          <h2 className="text-lg font-semibold text-slate-900 dark:text-white">题目详情</h2>
        </div>
        <button onClick={onClose} className="p-1 text-slate-400 hover:text-slate-600 rounded-lg hover:bg-slate-100">
          <X className="w-5 h-5" />
        </button>
      </div>

      <div className="p-6 space-y-6">
        {/* 题目信息 */}
        <div className="space-y-3">
          <div className="flex items-center gap-2">
            <span className="px-2.5 py-0.5 text-xs font-medium rounded-full bg-primary-50 text-primary-600 dark:bg-primary-900/30 dark:text-primary-400">
              {detail.questionType}
            </span>
            {detail.category && (
              <span className="px-2.5 py-0.5 text-xs font-medium rounded-full bg-slate-100 text-slate-600 dark:bg-slate-700 dark:text-slate-300">
                {detail.category}
              </span>
            )}
            {detail.score != null && (
              <span className="px-2.5 py-0.5 text-xs font-medium rounded-full bg-amber-50 text-amber-600 dark:bg-amber-900/30 dark:text-amber-400">
                {detail.score} 分
              </span>
            )}
          </div>

          <div className="text-sm text-slate-700 dark:text-slate-300 leading-relaxed whitespace-pre-wrap">
            {detail.question}
          </div>

          {detail.feedback && (
            <div className="bg-blue-50 dark:bg-blue-900/20 rounded-lg p-3">
              <p className="text-xs font-medium text-blue-600 dark:text-blue-400 mb-1">AI 反馈</p>
              <p className="text-sm text-blue-700 dark:text-blue-300">{detail.feedback}</p>
            </div>
          )}
        </div>

        {/* 标签 */}
        <div>
          <div className="flex items-center gap-1.5 mb-2 text-sm font-medium text-slate-600 dark:text-slate-400">
            <Tag className="w-4 h-4" />
            标签
          </div>
          <div className="flex flex-wrap gap-1.5">
            {detail.tags.length > 0 ? (
              detail.tags.map((tag) => (
                <span
                  key={tag}
                  className="px-2.5 py-0.5 text-xs font-medium rounded-full bg-slate-100 text-slate-600 dark:bg-slate-700 dark:text-slate-300"
                >
                  {tag}
                </span>
              ))
            ) : (
              <span className="text-xs text-slate-400">暂无标签</span>
            )}
          </div>
        </div>

        {/* 笔记 */}
        <div>
          <div className="flex items-center gap-1.5 mb-2 text-sm font-medium text-slate-600 dark:text-slate-400">
            <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z" />
            </svg>
            笔记
          </div>
          <NoteEditor
            questionBankId={detail.id}
            initialNote={detail.note}
            onSaved={(note) => setDetail({ ...detail, note })}
          />
        </div>

        {/* 时间信息 */}
        <div className="flex items-center gap-4 text-xs text-slate-400 dark:text-slate-500 pt-2 border-t border-slate-100 dark:border-slate-700">
          <span className="flex items-center gap-1">
            <Calendar className="w-3.5 h-3.5" />
            收藏于 {formatDate(detail.createdAt)}
          </span>
          <span className="flex items-center gap-1">
            <Clock className="w-3.5 h-3.5" />
            更新于 {formatDate(detail.updatedAt)}
          </span>
        </div>
      </div>
    </div>
  );
}