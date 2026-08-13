import { request } from './request';
import type { QuestionBankItem, QuestionBankDetail, QuestionBankTag, PageResult } from '../types/questionBank';

/**
 * 收藏题目请求
 */
export interface CollectQuestionRequest {
  sessionId: string;
  questionIndex: number;
  tags?: string[];
  note?: string;
}

/**
 * 更新笔记请求
 */
export interface UpdateNoteRequest {
  note: string;
}

/**
 * 标签操作请求
 */
export interface TagActionRequest {
  name?: string;
  tagName?: string;
}

/**
 * 合并标签请求
 */
export interface MergeTagsRequest {
  sourceTagId: number;
  targetTagId: number;
}

export const questionBankApi = {
  // ==================== 收藏管理 ====================

  /**
   * 收藏题目
   */
  async collectQuestion(req: CollectQuestionRequest): Promise<QuestionBankDetail> {
    return request.post<QuestionBankDetail>('/api/question-bank/collect', req);
  },

  /**
   * 取消收藏
   */
  async uncollectQuestion(id: number): Promise<void> {
    return request.delete<void>(`/api/question-bank/${id}`);
  },

  /**
   * 分页查询收藏列表
   */
  async listQuestions(params: {
    page?: number;
    size?: number;
    category?: string;
    tags?: string[];
    scoreMin?: number;
    scoreMax?: number;
  }): Promise<PageResult<QuestionBankItem>> {
    return request.get<PageResult<QuestionBankItem>>('/api/question-bank', { params });
  },

  /**
   * 获取题目详情
   */
  async getQuestionDetail(id: number): Promise<QuestionBankDetail> {
    return request.get<QuestionBankDetail>(`/api/question-bank/${id}`);
  },

  /**
   * 按会话和题目索引查询收藏状态
   */
  async getQuestionBySession(sessionId: string, questionIndex: number): Promise<QuestionBankDetail | null> {
    return request.get<QuestionBankDetail | null>('/api/question-bank/by-session', {
      params: { sessionId, questionIndex },
    });
  },

  // ==================== 笔记管理 ====================

  /**
   * 更新笔记
   */
  async updateNote(id: number, note: string): Promise<QuestionBankDetail> {
    return request.put<QuestionBankDetail>(`/api/question-bank/${id}/note`, { note });
  },

  /**
   * 删除笔记
   */
  async deleteNote(id: number): Promise<void> {
    return request.delete<void>(`/api/question-bank/${id}/note`);
  },

  // ==================== 标签管理 ====================

  /**
   * 获取标签列表
   */
  async listTags(): Promise<QuestionBankTag[]> {
    return request.get<QuestionBankTag[]>('/api/question-bank/tags');
  },

  /**
   * 创建标签
   */
  async createTag(name: string): Promise<QuestionBankTag> {
    return request.post<QuestionBankTag>('/api/question-bank/tags', { name });
  },

  /**
   * 重命名标签
   */
  async renameTag(id: number, name: string): Promise<QuestionBankTag> {
    return request.put<QuestionBankTag>(`/api/question-bank/tags/${id}`, { name });
  },

  /**
   * 合并标签
   */
  async mergeTags(req: MergeTagsRequest): Promise<void> {
    return request.post<void>('/api/question-bank/tags/merge', req);
  },

  /**
   * 删除标签
   */
  async deleteTag(id: number): Promise<void> {
    return request.delete<void>(`/api/question-bank/tags/${id}`);
  },

  /**
   * 为题目标签添加标签
   */
  async addTagToQuestion(questionBankId: number, tagName: string): Promise<void> {
    return request.post<void>(`/api/question-bank/${questionBankId}/tags`, { tagName });
  },

  /**
   * 移除题目标签
   */
  async removeTagFromQuestion(questionBankId: number, tagName: string): Promise<void> {
    return request.delete<void>(`/api/question-bank/${questionBankId}/tags/${encodeURIComponent(tagName)}`);
  },
};