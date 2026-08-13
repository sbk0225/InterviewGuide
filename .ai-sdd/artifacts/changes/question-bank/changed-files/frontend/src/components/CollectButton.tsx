import { useState, useCallback } from 'react';
import { Bookmark, BookmarkCheck, Loader2 } from 'lucide-react';
import { questionBankApi } from '../api/questionBank';

interface CollectButtonProps {
  sessionId: string;
  questionIndex: number;
  /** 初始收藏状态 */
  initialCollected?: boolean;
  /** 收藏成功回调 */
  onCollect?: () => void;
  /** 取消收藏回调 */
  onUncollect?: () => void;
}

/**
 * 收藏按钮组件
 * 用于面试题面板中，点击可收藏/取消收藏当前题目
 */
export default function CollectButton({
  sessionId,
  questionIndex,
  initialCollected = false,
  onCollect,
  onUncollect,
}: CollectButtonProps) {
  const [collected, setCollected] = useState(initialCollected);
  const [loading, setLoading] = useState(false);

  const handleToggle = useCallback(async () => {
    if (loading) return;
    setLoading(true);
    try {
      if (collected) {
        // 先查询收藏记录 ID，再取消收藏
        const detail = await questionBankApi.getQuestionBySession(sessionId, questionIndex);
        if (detail) {
          await questionBankApi.uncollectQuestion(detail.id);
          setCollected(false);
          onUncollect?.();
        }
      } else {
        await questionBankApi.collectQuestion({
          sessionId,
          questionIndex,
        });
        setCollected(true);
        onCollect?.();
      }
    } catch (err) {
      console.error('收藏操作失败:', err);
    } finally {
      setLoading(false);
    }
  }, [loading, collected, sessionId, questionIndex, onCollect, onUncollect]);

  return (
    <button
      onClick={handleToggle}
      disabled={loading}
      className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-sm font-medium transition-all
        ${collected
          ? 'bg-primary-50 text-primary-600 border border-primary-200 hover:bg-primary-100'
          : 'bg-slate-50 text-slate-500 border border-slate-200 hover:bg-slate-100 hover:text-slate-700'
        }
        ${loading ? 'opacity-50 cursor-not-allowed' : 'cursor-pointer'}`}
      title={collected ? '取消收藏' : '收藏本题'}
    >
      {loading ? (
        <Loader2 className="w-4 h-4 animate-spin" />
      ) : collected ? (
        <BookmarkCheck className="w-4 h-4" />
      ) : (
        <Bookmark className="w-4 h-4" />
      )}
      <span>{collected ? '已收藏' : '收藏'}</span>
    </button>
  );
}