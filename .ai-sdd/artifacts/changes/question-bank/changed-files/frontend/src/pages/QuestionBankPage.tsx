import { useState, useEffect, useCallback } from 'react';
import {
  BookmarkCheck, Tag, Search, Filter, ChevronLeft, ChevronRight,
  Loader2, ChevronDown, Trash2, BookOpen,
} from 'lucide-react';
import { questionBankApi } from '../api/questionBank';
import type { QuestionBankItem, QuestionBankTag } from '../types/questionBank';
import QuestionDetailModal from '../components/QuestionDetailModal';
import TagManageModal from '../components/TagManageModal';

/**
 * 题库页面
 * 展示收藏的题目列表，支持分页、分类筛选、标签筛选、评分筛选
 * 点击题目可查看详情（含笔记编辑）
 */
export default function QuestionBankPage() {
  const [questions, setQuestions] = useState<QuestionBankItem[]>([]);
  const [totalPages, setTotalPages] = useState(0);
  const [totalElements, setTotalElements] = useState(0);
  const [page, setPage] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  // 筛选
  const [searchCategory, setSearchCategory] = useState('');
  const [selectedTags, setSelectedTags] = useState<string[]>([]);
  const [allTags, setAllTags] = useState<QuestionBankTag[]>([]);
  const [showTagFilter, setShowTagFilter] = useState(false);
  const [scoreMin, setScoreMin] = useState<number | undefined>();
  const [scoreMax, setScoreMax] = useState<number | undefined>();

  // 详情面板
  const [selectedId, setSelectedId] = useState<number | null>(null);

  // 标签管理面板
  const [showTagManage, setShowTagManage] = useState(false);

  const loadQuestions = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const result = await questionBankApi.listQuestions({
        page,
        size: 20,
        category: searchCategory || undefined,
        tags: selectedTags.length > 0 ? selectedTags : undefined,
        scoreMin,
        scoreMax,
      });
      setQuestions(result.content);
      setTotalPages(result.totalPages);
      setTotalElements(result.totalElements);
    } catch (err: any) {
      setError(err.message || '加载题库失败');
    } finally {
      setLoading(false);
    }
  }, [page, searchCategory, selectedTags, scoreMin, scoreMax]);

  const loadTags = useCallback(async () => {
    try {
      const data = await questionBankApi.listTags();
      setAllTags(data);
    } catch {
      // 静默失败
    }
  }, []);

  useEffect(() => {
    loadQuestions();
  }, [loadQuestions]);

  useEffect(() => {
    loadTags();
  }, [loadTags]);

  const handleDelete = async (id: number) => {
    if (!confirm('确定取消收藏？')) return;
    try {
      await questionBankApi.uncollectQuestion(id);
      await loadQuestions();
    } catch (err: any) {
      setError(err.message || '取消收藏失败');
    }
  };

  const toggleTagFilter = (tag: string) => {
    setSelectedTags((prev) =>
      prev.includes(tag) ? prev.filter((t) => t !== tag) : [...prev, tag]
    );
    setPage(0);
  };

  const formatDate = (dateStr: string) => {
    const d = new Date(dateStr);
    return d.toLocaleDateString('zh-CN', {
      month: '2-digit',
      day: '2-digit',
      hour: '2-digit',
      minute: '2-digit',
    });
  };

  return (
    <div className="max-w-5xl mx-auto">
      {/* Header */}
      <div className="flex items-center justify-between mb-6">
        <div className="flex items-center gap-3">
          <BookmarkCheck className="w-6 h-6 text-primary-500" />
          <h1 className="text-xl font-bold text-slate-900 dark:text-white">我的题库</h1>
          {totalElements > 0 && (
            <span className="text-sm text-slate-400">共 {totalElements} 题</span>
          )}
        </div>
        <button
          onClick={() => setShowTagManage(true)}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 text-sm text-slate-500 hover:text-slate-700 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-700"
        >
          <Tag className="w-4 h-4" />
          管理标签
        </button>
      </div>

      {/* Filters */}
      <div className="flex flex-wrap items-center gap-3 mb-4">
        {/* 分类搜索 */}
        <div className="relative flex-1 max-w-xs">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
          <input
            value={searchCategory}
            onChange={(e) => { setSearchCategory(e.target.value); setPage(0); }}
            placeholder="按分类搜索..."
            className="w-full pl-9 pr-3 py-2 text-sm border border-slate-200 dark:border-slate-600 rounded-lg bg-white dark:bg-slate-700 focus:outline-none focus:ring-2 focus:ring-primary-500/20"
          />
        </div>

        {/* 标签筛选 */}
        <div className="relative">
          <button
            onClick={() => setShowTagFilter(!showTagFilter)}
            className={`inline-flex items-center gap-1.5 px-3 py-2 text-sm rounded-lg border transition-colors
              ${selectedTags.length > 0
                ? 'bg-primary-50 text-primary-600 border-primary-200'
                : 'bg-white dark:bg-slate-700 text-slate-500 border-slate-200 dark:border-slate-600 hover:bg-slate-50'
              }`}
          >
            <Filter className="w-4 h-4" />
            标签
            {selectedTags.length > 0 && (
              <span className="px-1.5 py-0.5 text-xs bg-primary-500 text-white rounded-full">
                {selectedTags.length}
              </span>
            )}
            <ChevronDown className="w-3 h-3" />
          </button>
          {showTagFilter && (
            <div className="absolute top-full left-0 mt-1 w-56 bg-white dark:bg-slate-700 rounded-lg shadow-lg border border-slate-200 dark:border-slate-600 z-10 p-2">
              {allTags.length === 0 ? (
                <p className="text-xs text-slate-400 p-2">暂无标签</p>
              ) : (
                <div className="flex flex-wrap gap-1">
                  {allTags.map((tag) => (
                    <button
                      key={tag.id}
                      onClick={() => toggleTagFilter(tag.name)}
                      className={`px-2 py-1 text-xs rounded-full transition-colors
                        ${selectedTags.includes(tag.name)
                          ? 'bg-primary-100 text-primary-600'
                          : 'text-slate-500 hover:bg-slate-100 dark:hover:bg-slate-600'
                        }`}
                    >
                      {tag.name}
                    </button>
                  ))}
                </div>
              )}
              {selectedTags.length > 0 && (
                <button
                  onClick={() => { setSelectedTags([]); setShowTagFilter(false); }}
                  className="w-full mt-2 px-2 py-1 text-xs text-slate-400 hover:text-slate-600 text-center"
                >
                  清除筛选
                </button>
              )}
            </div>
          )}
        </div>

        {/* 评分筛选 */}
        <div className="flex items-center gap-1 text-sm">
          <input
            type="number"
            placeholder="最低分"
            value={scoreMin ?? ''}
            onChange={(e) => { setScoreMin(e.target.value ? Number(e.target.value) : undefined); setPage(0); }}
            className="w-16 px-2 py-2 text-sm border border-slate-200 dark:border-slate-600 rounded-lg bg-white dark:bg-slate-700 focus:outline-none focus:ring-2 focus:ring-primary-500/20"
            min={0}
            max={100}
          />
          <span className="text-slate-400">-</span>
          <input
            type="number"
            placeholder="最高分"
            value={scoreMax ?? ''}
            onChange={(e) => { setScoreMax(e.target.value ? Number(e.target.value) : undefined); setPage(0); }}
            className="w-16 px-2 py-2 text-sm border border-slate-200 dark:border-slate-600 rounded-lg bg-white dark:bg-slate-700 focus:outline-none focus:ring-2 focus:ring-primary-500/20"
            min={0}
            max={100}
          />
        </div>
      </div>

      {/* Error */}
      {error && (
        <div className="p-4 mb-4 text-sm text-red-600 bg-red-50 rounded-lg">{error}</div>
      )}

      {/* Content */}
      {loading ? (
        <div className="flex justify-center py-12">
          <Loader2 className="w-8 h-8 text-primary-500 animate-spin" />
        </div>
      ) : questions.length === 0 ? (
        <div className="text-center py-16 text-slate-400">
          <BookOpen className="w-12 h-12 mx-auto mb-3 opacity-50" />
          <p className="text-lg font-medium mb-1">题库为空</p>
          <p className="text-sm">在面试中点击收藏按钮，题目将出现在这里</p>
        </div>
      ) : (
        <div className="space-y-2">
          {questions.map((item) => (
            <div
              key={item.id}
              className="group flex items-start gap-3 p-4 bg-white dark:bg-slate-800 rounded-lg border border-slate-200 dark:border-slate-700 hover:border-primary-200 dark:hover:border-primary-700 transition-colors cursor-pointer"
              onClick={() => setSelectedId(item.id)}
            >
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2 mb-1.5">
                  <span className="px-2 py-0.5 text-xs font-medium rounded-full bg-primary-50 text-primary-600 dark:bg-primary-900/30 dark:text-primary-400">
                    {item.questionType}
                  </span>
                  {item.category && (
                    <span className="px-2 py-0.5 text-xs rounded-full bg-slate-100 text-slate-500 dark:bg-slate-700 dark:text-slate-400">
                      {item.category}
                    </span>
                  )}
                  {item.score != null && (
                    <span className="text-xs text-amber-500">{item.score} 分</span>
                  )}
                  <span className="text-xs text-slate-400 ml-auto">
                    {formatDate(item.createdAt)}
                  </span>
                </div>
                <p className="text-sm text-slate-700 dark:text-slate-300 line-clamp-2 leading-relaxed">
                  {item.question}
                </p>
                {item.tags.length > 0 && (
                  <div className="flex flex-wrap gap-1 mt-2">
                    {item.tags.map((tag) => (
                      <span
                        key={tag}
                        className="px-2 py-0.5 text-xs rounded-full bg-slate-100 text-slate-500 dark:bg-slate-700 dark:text-slate-400"
                      >
                        {tag}
                      </span>
                    ))}
                  </div>
                )}
              </div>
              <button
                onClick={(e) => { e.stopPropagation(); handleDelete(item.id); }}
                className="p-1.5 text-slate-300 hover:text-red-500 rounded-lg hover:bg-red-50 opacity-0 group-hover:opacity-100 transition-all shrink-0"
                title="取消收藏"
              >
                <Trash2 className="w-4 h-4" />
              </button>
            </div>
          ))}
        </div>
      )}

      {/* Pagination */}
      {totalPages > 1 && (
        <div className="flex items-center justify-center gap-2 mt-6">
          <button
            onClick={() => setPage(Math.max(0, page - 1))}
            disabled={page === 0}
            className="p-2 text-slate-400 hover:text-slate-600 rounded-lg hover:bg-slate-100 disabled:opacity-50"
          >
            <ChevronLeft className="w-5 h-5" />
          </button>
          {Array.from({ length: totalPages }, (_, i) => (
            <button
              key={i}
              onClick={() => setPage(i)}
              className={`w-8 h-8 text-sm rounded-lg transition-colors
                ${i === page
                  ? 'bg-primary-500 text-white'
                  : 'text-slate-500 hover:bg-slate-100 dark:hover:bg-slate-700'
                }`}
            >
              {i + 1}
            </button>
          ))}
          <button
            onClick={() => setPage(Math.min(totalPages - 1, page + 1))}
            disabled={page >= totalPages - 1}
            className="p-2 text-slate-400 hover:text-slate-600 rounded-lg hover:bg-slate-100 disabled:opacity-50"
          >
            <ChevronRight className="w-5 h-5" />
          </button>
        </div>
      )}

      {/* Detail Panel */}
      {selectedId != null && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/30" onClick={() => setSelectedId(null)}>
          <div className="w-full max-w-2xl max-h-[85vh] overflow-y-auto mx-4" onClick={(e) => e.stopPropagation()}>
            <QuestionDetailModal questionId={selectedId} onClose={() => setSelectedId(null)} />
          </div>
        </div>
      )}

      {/* Tag Manage Modal */}
      {showTagManage && <TagManageModal onClose={() => { setShowTagManage(false); loadTags(); }} />}
    </div>
  );
}