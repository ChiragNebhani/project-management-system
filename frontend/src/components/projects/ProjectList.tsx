/**
 * Project list component with filtering and creation.
 */

import React, { useState } from 'react';
import { useQuery, useMutation } from '@apollo/client';
import { GET_PROJECTS } from '../../graphql/queries';
import { CREATE_PROJECT, DELETE_PROJECT } from '../../graphql/mutations';
import { Project, ProjectStatus } from '../../types';
import {
  Card,
  Button,
  LoadingSpinner,
  EmptyState,
  ErrorMessage,
  Badge,
  Modal,
  Input,
  Select,
} from '../ui';
import ProjectForm from './ProjectForm';

const ProjectList: React.FC = () => {
  const organizationSlug = localStorage.getItem('organizationSlug') || 'acme-corp';
  const [statusFilter, setStatusFilter] = useState<string>('');
  const [searchQuery, setSearchQuery] = useState<string>('');
  const [isCreateModalOpen, setIsCreateModalOpen] = useState(false);
  const [selectedProject, setSelectedProject] = useState<Project | null>(null);

  const { data, loading, error, refetch } = useQuery(GET_PROJECTS, {
    variables: {
      organizationSlug,
      status: statusFilter || undefined,
      search: searchQuery || undefined,
    },
  });

  const [createProject, { loading: creating }] = useMutation(CREATE_PROJECT, {
    onCompleted: () => {
      setIsCreateModalOpen(false);
      refetch();
    },
  });

  const [deleteProject] = useMutation(DELETE_PROJECT, {
    onCompleted: () => {
      refetch();
    },
  });

  const handleCreateProject = async (formData: any) => {
    await createProject({
      variables: {
        organizationSlug,
        ...formData,
      },
    });
  };

  const handleDeleteProject = async (id: string) => {
    if (window.confirm('Are you sure you want to delete this project?')) {
      await deleteProject({
        variables: { id, organizationSlug },
      });
    }
  };

  const getStatusBadge = (status: ProjectStatus) => {
    const variants: Record<ProjectStatus, 'success' | 'warning' | 'danger' | 'info'> = {
      ACTIVE: 'success',
      COMPLETED: 'info',
      ON_HOLD: 'warning',
      ARCHIVED: 'danger',
    };
    return <Badge variant={variants[status]}>{status.replace('_', ' ')}</Badge>;
  };

  if (loading && !data) return <LoadingSpinner />;
  if (error) return <ErrorMessage message={error.message} onRetry={() => refetch()} />;

  const projects: Project[] = data?.projects || [];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <h1 className="text-3xl font-bold text-gray-900">Projects</h1>
        <Button onClick={() => setIsCreateModalOpen(true)}>
          Create Project
        </Button>
      </div>

      {/* Filters */}
      <div className="flex gap-4">
        <div className="flex-1 max-w-md">
          <Input
            type="text"
            placeholder="Search projects..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
          />
        </div>
        <Select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="w-48"
          options={[
            { value: '', label: 'All Statuses' },
            { value: 'ACTIVE', label: 'Active' },
            { value: 'COMPLETED', label: 'Completed' },
            { value: 'ON_HOLD', label: 'On Hold' },
            { value: 'ARCHIVED', label: 'Archived' },
          ]}
        />
      </div>

      {/* Project List */}
      {projects.length === 0 ? (
        <EmptyState
          title="No projects found"
          description="Get started by creating your first project"
          action={{
            label: 'Create Project',
            onClick: () => setIsCreateModalOpen(true),
          }}
        />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {projects.map((project) => (
            <Card
              key={project.id}
              className="hover:shadow-lg transition-shadow cursor-pointer"
              onClick={() => setSelectedProject(project)}
            >
              <div className="space-y-3">
                <div className="flex items-start justify-between">
                  <h3 className="text-lg font-semibold text-gray-900 line-clamp-2">
                    {project.name}
                  </h3>
                  {getStatusBadge(project.status)}
                </div>

                <p className="text-sm text-gray-600 line-clamp-2">
                  {project.description || 'No description'}
                </p>

                {/* Statistics */}
                <div className="pt-3 border-t border-gray-200">
                  <div className="flex items-center justify-between text-sm">
                    <span className="text-gray-500">Tasks</span>
                    <span className="font-medium">
                      {project.completedTasks}/{project.taskCount}
                    </span>
                  </div>
                  <div className="mt-2">
                    <div className="flex items-center justify-between text-xs mb-1">
                      <span className="text-gray-500">Progress</span>
                      <span className="font-medium text-primary-600">
                        {project.completionRate?.toFixed(0)}%
                      </span>
                    </div>
                    <div className="w-full bg-gray-200 rounded-full h-2">
                      <div
                        className="bg-primary-600 h-2 rounded-full transition-all"
                        style={{ width: `${project.completionRate}%` }}
                      />
                    </div>
                  </div>
                </div>

                {project.dueDate && (
                  <div className="text-sm text-gray-500">
                    Due: {new Date(project.dueDate).toLocaleDateString()}
                  </div>
                )}

                {/* Actions */}
                <div className="flex gap-2 pt-3 border-t border-gray-200">
                  <Button
                    variant="secondary"
                    className="flex-1 text-sm"
                    onClick={(e) => {
                      e.stopPropagation();
                      window.location.href = `/projects/${project.id}`;
                    }}
                  >
                    View Tasks
                  </Button>
                  <Button
                    variant="danger"
                    className="text-sm"
                    onClick={(e) => {
                      e.stopPropagation();
                      handleDeleteProject(project.id);
                    }}
                  >
                    Delete
                  </Button>
                </div>
              </div>
            </Card>
          ))}
        </div>
      )}

      {/* Create Project Modal */}
      <Modal
        isOpen={isCreateModalOpen}
        onClose={() => setIsCreateModalOpen(false)}
        title="Create New Project"
      >
        <ProjectForm
          onSubmit={handleCreateProject}
          onCancel={() => setIsCreateModalOpen(false)}
          loading={creating}
        />
      </Modal>

      {/* Project Details Modal */}
      {selectedProject && (
        <Modal
          isOpen={!!selectedProject}
          onClose={() => setSelectedProject(null)}
          title={selectedProject.name}
        >
          <div className="space-y-4">
            <div>
              <h4 className="text-sm font-medium text-gray-700 mb-2">Description</h4>
              <p className="text-gray-600">
                {selectedProject.description || 'No description provided'}
              </p>
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <h4 className="text-sm font-medium text-gray-700 mb-1">Status</h4>
                {getStatusBadge(selectedProject.status)}
              </div>
              <div>
                <h4 className="text-sm font-medium text-gray-700 mb-1">Due Date</h4>
                <p className="text-gray-600">
                  {selectedProject.dueDate
                    ? new Date(selectedProject.dueDate).toLocaleDateString()
                    : 'No due date'}
                </p>
              </div>
            </div>
            <div className="pt-4 border-t">
              <Button
                className="w-full"
                onClick={() => {
                  window.location.href = `/projects/${selectedProject.id}`;
                }}
              >
                View Tasks
              </Button>
            </div>
          </div>
        </Modal>
      )}
    </div>
  );
};

export default ProjectList;
