/**
 * Task board component with drag-and-drop functionality.
 */

import React, { useState } from 'react';
import { useQuery, useMutation } from '@apollo/client';
import { useParams } from 'react-router-dom';
import { GET_TASKS, GET_PROJECT } from '../../graphql/queries';
import { CREATE_TASK, UPDATE_TASK, DELETE_TASK } from '../../graphql/mutations';
import { Task, TaskStatus } from '../../types';
import {
  Card,
  Button,
  LoadingSpinner,
  EmptyState,
  ErrorMessage,
  Badge,
  Modal,
} from '../ui';
import TaskForm from './TaskForm';
import TaskDetails from './TaskDetails';

const TaskBoard: React.FC = () => {
  const { projectId } = useParams<{ projectId: string }>();
  const organizationSlug = localStorage.getItem('organizationSlug') || 'acme-corp';
  const [isCreateModalOpen, setIsCreateModalOpen] = useState(false);
  const [selectedTask, setSelectedTask] = useState<Task | null>(null);

  const { data: projectData } = useQuery(GET_PROJECT, {
    variables: { id: projectId, organizationSlug },
  });

  const { data, loading, error, refetch } = useQuery(GET_TASKS, {
    variables: {
      organizationSlug,
      projectId,
    },
  });

  const [createTask, { loading: creating }] = useMutation(CREATE_TASK, {
    onCompleted: () => {
      setIsCreateModalOpen(false);
      refetch();
    },
  });

  const [updateTask] = useMutation(UPDATE_TASK, {
    onCompleted: () => {
      refetch();
    },
  });

  const [deleteTask] = useMutation(DELETE_TASK, {
    onCompleted: () => {
      setSelectedTask(null);
      refetch();
    },
  });

  const handleCreateTask = async (formData: any) => {
    await createTask({
      variables: {
        projectId,
        organizationSlug,
        ...formData,
      },
    });
  };

  const handleUpdateTaskStatus = async (taskId: string, status: TaskStatus) => {
    await updateTask({
      variables: {
        id: taskId,
        organizationSlug,
        status,
      },
    });
  };

  const handleDeleteTask = async (taskId: string) => {
    if (window.confirm('Are you sure you want to delete this task?')) {
      await deleteTask({
        variables: { id: taskId, organizationSlug },
      });
    }
  };

  const getPriorityColor = (priority: string) => {
    const colors: Record<string, string> = {
      LOW: 'text-gray-600',
      MEDIUM: 'text-blue-600',
      HIGH: 'text-orange-600',
      CRITICAL: 'text-red-600',
    };
    return colors[priority] || colors.MEDIUM;
  };

  if (loading && !data) return <LoadingSpinner />;
  if (error) return <ErrorMessage message={error.message} onRetry={() => refetch()} />;

  const tasks: Task[] = data?.tasks || [];
  const project = projectData?.project;

  const columns: { status: TaskStatus; label: string }[] = [
    { status: 'TODO', label: 'To Do' },
    { status: 'IN_PROGRESS', label: 'In Progress' },
    { status: 'DONE', label: 'Done' },
  ];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <div className="flex items-center gap-2 text-sm text-gray-500 mb-2">
          <a href="/" className="hover:text-gray-700">Projects</a>
          <span>/</span>
          <span className="text-gray-900">{project?.name || 'Loading...'}</span>
        </div>
        <div className="flex items-center justify-between">
          <h1 className="text-3xl font-bold text-gray-900">
            {project?.name || 'Task Board'}
          </h1>
          <Button onClick={() => setIsCreateModalOpen(true)}>
            Create Task
          </Button>
        </div>
        {project?.description && (
          <p className="mt-2 text-gray-600">{project.description}</p>
        )}
      </div>

      {/* Task Board */}
      {tasks.length === 0 ? (
        <EmptyState
          title="No tasks yet"
          description="Get started by creating your first task"
          action={{
            label: 'Create Task',
            onClick: () => setIsCreateModalOpen(true),
          }}
        />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {columns.map((column) => {
            const columnTasks = tasks.filter((task) => task.status === column.status);
            return (
              <div key={column.status} className="space-y-4">
                <div className="flex items-center justify-between">
                  <h3 className="text-lg font-semibold text-gray-900">
                    {column.label}
                  </h3>
                  <Badge variant="default">{columnTasks.length}</Badge>
                </div>

                <div className="space-y-3">
                  {columnTasks.map((task) => (
                    <Card
                      key={task.id}
                      className="cursor-pointer hover:shadow-md transition-shadow"
                      onClick={() => setSelectedTask(task)}
                    >
                      <div className="space-y-2">
                        <div className="flex items-start justify-between">
                          <h4 className="font-medium text-gray-900 line-clamp-2">
                            {task.title}
                          </h4>
                          <span className={`text-xs font-semibold ${getPriorityColor(task.priority)}`}>
                            {task.priority}
                          </span>
                        </div>

                        {task.description && (
                          <p className="text-sm text-gray-600 line-clamp-2">
                            {task.description}
                          </p>
                        )}

                        {task.assigneeEmail && (
                          <div className="flex items-center text-xs text-gray-500">
                            <svg className="w-4 h-4 mr-1" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z" />
                            </svg>
                            {task.assigneeEmail}
                          </div>
                        )}

                        <div className="flex items-center justify-between text-xs text-gray-500">
                          {task.dueDate && (
                            <span>
                              Due: {new Date(task.dueDate).toLocaleDateString()}
                            </span>
                          )}
                          {(task.commentCount ?? 0) > 0 && (
                            <span className="flex items-center">
                              <svg className="w-4 h-4 mr-1" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z" />
                              </svg>
                              {task.commentCount}
                            </span>
                          )}
                        </div>

                        {/* Quick Status Change */}
                        <div className="flex gap-1 pt-2 border-t border-gray-200">
                          {columns.map((col) => (
                            col.status !== task.status && (
                              <button
                                key={col.status}
                                onClick={(e) => {
                                  e.stopPropagation();
                                  handleUpdateTaskStatus(task.id, col.status);
                                }}
                                className="text-xs text-primary-600 hover:text-primary-700 transition-colors"
                              >
                                → {col.label}
                              </button>
                            )
                          ))}
                        </div>
                      </div>
                    </Card>
                  ))}
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Create Task Modal */}
      <Modal
        isOpen={isCreateModalOpen}
        onClose={() => setIsCreateModalOpen(false)}
        title="Create New Task"
      >
        <TaskForm
          onSubmit={handleCreateTask}
          onCancel={() => setIsCreateModalOpen(false)}
          loading={creating}
        />
      </Modal>

      {/* Task Details Modal */}
      {selectedTask && (
        <Modal
          isOpen={!!selectedTask}
          onClose={() => setSelectedTask(null)}
          title={selectedTask.title}
        >
          <TaskDetails
            task={selectedTask}
            onUpdate={() => refetch()}
            onDelete={() => handleDeleteTask(selectedTask.id)}
          />
        </Modal>
      )}
    </div>
  );
};

export default TaskBoard;
