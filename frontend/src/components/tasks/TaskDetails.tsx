/**
 * Task details component with comments.
 */

import React, { useState } from 'react';
import { useQuery, useMutation } from '@apollo/client';
import { GET_TASK_COMMENTS } from '../../graphql/queries';
import { CREATE_TASK_COMMENT } from '../../graphql/mutations';
import { Task } from '../../types';
import { Button, Badge, TextArea, LoadingSpinner } from '../ui';

interface TaskDetailsProps {
  task: Task;
  onUpdate: () => void;
  onDelete: () => void;
}

const TaskDetails: React.FC<TaskDetailsProps> = ({ task, onUpdate, onDelete }) => {
  const organizationSlug = localStorage.getItem('organizationSlug') || 'acme-corp';
  const [commentContent, setCommentContent] = useState('');
  const [authorEmail, setAuthorEmail] = useState('');

  const { data, loading, refetch } = useQuery(GET_TASK_COMMENTS, {
    variables: {
      taskId: task.id,
      organizationSlug,
    },
  });

  const [createComment, { loading: creating }] = useMutation(CREATE_TASK_COMMENT, {
    onCompleted: () => {
      setCommentContent('');
      refetch();
      onUpdate();
    },
  });

  const handleSubmitComment = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!commentContent.trim() || !authorEmail.trim()) return;

    await createComment({
      variables: {
        taskId: task.id,
        organizationSlug,
        content: commentContent,
        authorEmail,
      },
    });
  };

  const getPriorityBadge = (priority: string) => {
    const variants: Record<string, 'success' | 'warning' | 'danger' | 'info'> = {
      LOW: 'info',
      MEDIUM: 'success',
      HIGH: 'warning',
      CRITICAL: 'danger',
    };
    return <Badge variant={variants[priority]}>{priority}</Badge>;
  };

  const comments = data?.taskComments || [];

  return (
    <div className="space-y-6">
      {/* Task Info */}
      <div className="space-y-3">
        <div>
          <h4 className="text-sm font-medium text-gray-700 mb-2">Description</h4>
          <p className="text-gray-600">{task.description || 'No description provided'}</p>
        </div>

        <div className="grid grid-cols-2 gap-4">
          <div>
            <h4 className="text-sm font-medium text-gray-700 mb-1">Status</h4>
            <Badge variant="info">{task.status.replace('_', ' ')}</Badge>
          </div>
          <div>
            <h4 className="text-sm font-medium text-gray-700 mb-1">Priority</h4>
            {getPriorityBadge(task.priority)}
          </div>
        </div>

        {task.assigneeEmail && (
          <div>
            <h4 className="text-sm font-medium text-gray-700 mb-1">Assignee</h4>
            <p className="text-gray-600">{task.assigneeEmail}</p>
          </div>
        )}

        {task.dueDate && (
          <div>
            <h4 className="text-sm font-medium text-gray-700 mb-1">Due Date</h4>
            <p className="text-gray-600">
              {new Date(task.dueDate).toLocaleString()}
            </p>
          </div>
        )}
      </div>

      {/* Comments Section */}
      <div className="pt-6 border-t border-gray-200">
        <h4 className="text-sm font-medium text-gray-700 mb-4">
          Comments ({comments.length})
        </h4>

        {loading ? (
          <LoadingSpinner size="sm" />
        ) : (
          <div className="space-y-3 mb-4">
            {comments.length === 0 ? (
              <p className="text-sm text-gray-500 italic">No comments yet</p>
            ) : (
              comments.map((comment: any) => (
                <div key={comment.id} className="bg-gray-50 rounded-lg p-3">
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-sm font-medium text-gray-900">
                      {comment.authorEmail}
                    </span>
                    <span className="text-xs text-gray-500">
                      {new Date(comment.createdAt).toLocaleDateString()}
                    </span>
                  </div>
                  <p className="text-sm text-gray-700">{comment.content}</p>
                </div>
              ))
            )}
          </div>
        )}

        {/* Add Comment Form */}
        <form onSubmit={handleSubmitComment} className="space-y-3">
          <input
            type="email"
            placeholder="Your email"
            value={authorEmail}
            onChange={(e) => setAuthorEmail(e.target.value)}
            className="input"
            required
          />
          <TextArea
            placeholder="Add a comment..."
            value={commentContent}
            onChange={(e) => setCommentContent(e.target.value)}
            required
          />
          <Button type="submit" loading={creating} className="w-full">
            Add Comment
          </Button>
        </form>
      </div>

      {/* Actions */}
      <div className="pt-6 border-t border-gray-200">
        <Button variant="danger" onClick={onDelete} className="w-full">
          Delete Task
        </Button>
      </div>
    </div>
  );
};

export default TaskDetails;
