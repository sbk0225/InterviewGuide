/**
 * 题库相关类型定义
 */

/** 收藏题目列表项（不含笔记） */
export interface QuestionBankItem {
  id: number;
  userId: number;
  sessionId: string;
  questionIndex: number;
  question: string;
  questionType: string;
  category: string;
  score: number | null;
  feedback: string | null;
  tags: string[];
  createdAt: string;
  updatedAt: string;
}

/** 收藏题目详情（含笔记） */
export interface QuestionBankDetail extends QuestionBankItem {
  note: string | null;
}

/** 标签 */
export interface QuestionBankTag {
  id: number;
  userId: number;
  name: string;
  isPreset: boolean;
  questionCount: number;
  createdAt: string;
}

/** 分页结果 */
export interface PageResult<T> {
  content: T[];
  totalElements: number;
  totalPages: number;
  number: number;
  size: number;
  first: boolean;
  last: boolean;
  empty: boolean;
}