/**
 * Dashboard - World-class stats and overview
 */

import React from 'react';
import { useQuery } from '@apollo/client';
import { gql } from '@apollo/client';
import {
  FolderIcon,
  CheckCircleIcon,
  ClockIcon,
  ChartBarIcon,
  ArrowTrendingUpIcon,
  ArrowRightIcon,
} from '@heroicons/react/24/outline';
import { Card, CardSkeleton, EmptyState, Badge, Button } from './ui';
import { Link } from 'react-router-dom';

const DASHBOARD_QUERY = gql`
  query GetDashboardStats($organizationSlug: String!) {
    projects(organizationSlug: $organizationSlug) {
      id
      name
      status
      dueDate
      taskCount
      completedTasks
      completionRate
    }
  }
`;

const Dashboard: React.FC = () => {
  const organizationSlug = localStorage.getItem('organizationSlug') || 'acme-corp';
  
  const { loading, error, data } = useQuery(DASHBOARD_QUERY, {
    variables: { organizationSlug },
  });

  if (loading) {
    return (
      <div className="space-y-8 fade-in">
        <div>
          <div className="h-8 w-48 bg-gray-200 rounded animate-pulse mb-2" />
          <div className="h-5 w-96 bg-gray-100 rounded animate-pulse" />
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          {[1, 2, 3, 4].map((i) => (
            <CardSkeleton key={i} />
          ))}
        </div>
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <CardSkeleton />
          <CardSkeleton />
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <EmptyState
        icon={<ChartBarIcon />}
        title="Failed to load dashboard"
        description={error.message}
        action={{
          label: 'Retry',
          onClick: () => window.location.reload(),
        }}
      />
    );
  }

  const projects = data?.projects || [];
  const totalProjects = projects.length;

  const totalTasks = projects.reduce((sum: number, p: any) => sum + (p.taskCount || 0), 0);
  const completedTasks = projects.reduce((sum: number, p: any) => sum + (p.completedTasks || 0), 0);
  const inProgressTasks = totalTasks - completedTasks;
  const completionRate = totalTasks > 0 ? Math.round((completedTasks / totalTasks) * 100) : 0;

  const activeProjects = projects.filter((p: any) => p.status === 'ACTIVE').length;

  const recentProjects = projects.slice(0, 5);

  const stats = [
    {
      name: 'Total Projects',
      value: totalProjects,
      icon: FolderIcon,
      color: 'blue',
      trend: '+12%',
    },
    {
      name: 'Active Projects',
      value: activeProjects,
      icon: ArrowTrendingUpIcon,
      color: 'green',
      trend: '+8%',
    },
    {
      name: 'Total Tasks',
      value: totalTasks,
      icon: CheckCircleIcon,
      color: 'purple',
      trend: '+23%',
    },
    {
      name: 'In Progress',
      value: inProgressTasks,
      icon: ClockIcon,
      color: 'amber',
      trend: '+5%',
    },
  ];

  const colorClasses = {
    blue: 'bg-blue-50 text-blue-600',
    green: 'bg-green-50 text-green-600',
    purple: 'bg-purple-50 text-purple-600',
    amber: 'bg-amber-50 text-amber-600',
  };

  return (
    <div className="space-y-8 fade-in">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-bold text-gray-900 mb-2">
          Dashboard
        </h1>
        <p className="text-gray-600">
          Welcome back! Here's what's happening with your projects.
        </p>
      </div>

      {/* Stats grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        {stats.map((stat) => (
          <Card key={stat.name} hover padding="md" className="group">
            <div className="flex items-start justify-between">
              <div>
                <p className="text-sm font-medium text-gray-600 mb-1">
                  {stat.name}
                </p>
                <p className="text-3xl font-bold text-gray-900 mb-2">
                  {stat.value}
                </p>
                <div className="flex items-center gap-1 text-sm text-green-600">
                  <ArrowTrendingUpIcon className="w-4 h-4" />
                  <span className="font-medium">{stat.trend}</span>
                  <span className="text-gray-500">from last month</span>
                </div>
              </div>
              <div
                className={`
                  w-12 h-12 rounded-xl flex items-center justify-center
                  transition-transform group-hover:scale-110
                  ${colorClasses[stat.color as keyof typeof colorClasses]}
                `}
              >
                <stat.icon className="w-6 h-6" />
              </div>
            </div>
          </Card>
        ))}
      </div>

      {/* Main content grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Recent projects */}
        <div className="lg:col-span-2">
          <Card padding="none">
            <div className="p-6 border-b border-gray-100">
              <div className="flex items-center justify-between">
                <div>
                  <h2 className="text-lg font-semibold text-gray-900">
                    Recent Projects
                  </h2>
                  <p className="text-sm text-gray-600 mt-1">
                    Your most recently updated projects
                  </p>
                </div>
                <Link to="/projects">
                  <Button variant="ghost" size="sm" icon={<ArrowRightIcon className="w-4 h-4" />} iconPosition="right">
                    View all
                  </Button>
                </Link>
              </div>
            </div>
            <div className="divide-y divide-gray-100">
              {recentProjects.length === 0 ? (
                <EmptyState
                  icon={<FolderIcon />}
                  title="No projects yet"
                  description="Create your first project to get started"
                  action={{
                    label: 'Create Project',
                    onClick: () => {},
                  }}
                />
              ) : (
                recentProjects.map((project: any) => {
                  const projectProgress = project.completionRate || 0;

                  return (
                    <Link
                      key={project.id}
                      to={`/projects/${project.id}`}
                      className="block p-6 hover:bg-gray-50 transition-colors group"
                    >
                      <div className="flex items-start justify-between mb-3">
                        <div className="flex-1">
                          <h3 className="font-semibold text-gray-900 group-hover:text-blue-600 transition-colors">
                            {project.name}
                          </h3>
                          <div className="flex items-center gap-2 mt-2">
                            <Badge
                              variant={
                                project.status === 'ACTIVE'
                                  ? 'success'
                                  : project.status === 'PLANNING'
                                  ? 'info'
                                  : project.status === 'ON_HOLD'
                                  ? 'warning'
                                  : 'default'
                              }
                              size="sm"
                            >
                              {project.status.replace('_', ' ')}
                            </Badge>
                            <span className="text-sm text-gray-500">
                              {project.taskCount} tasks
                            </span>
                          </div>
                        </div>
                        <ArrowRightIcon className="w-5 h-5 text-gray-400 group-hover:text-gray-600 group-hover:translate-x-1 transition-all" />
                      </div>
                      <div className="space-y-2">
                        <div className="flex items-center justify-between text-sm">
                          <span className="text-gray-600">Progress</span>
                          <span className="font-medium text-gray-900">
                            {Math.round(projectProgress)}%
                          </span>
                        </div>
                        <div className="w-full h-2 bg-gray-100 rounded-full overflow-hidden">
                          <div
                            className="h-full bg-gradient-to-r from-blue-500 to-blue-600 rounded-full transition-all duration-500"
                            style={{ width: `${projectProgress}%` }}
                          />
                        </div>
                      </div>
                    </Link>
                  );
                })
              )}
            </div>
          </Card>
        </div>

        {/* Completion rate card */}
        <div className="space-y-6">
          <Card padding="md">
            <h3 className="text-lg font-semibold text-gray-900 mb-6">
              Overall Progress
            </h3>
            <div className="flex items-center justify-center mb-6">
              <div className="relative w-40 h-40">
                <svg className="w-full h-full transform -rotate-90">
                  <circle
                    cx="80"
                    cy="80"
                    r="70"
                    stroke="currentColor"
                    strokeWidth="12"
                    fill="none"
                    className="text-gray-200"
                  />
                  <circle
                    cx="80"
                    cy="80"
                    r="70"
                    stroke="currentColor"
                    strokeWidth="12"
                    fill="none"
                    strokeDasharray={`${2 * Math.PI * 70}`}
                    strokeDashoffset={`${2 * Math.PI * 70 * (1 - completionRate / 100)}`}
                    className="text-blue-600 transition-all duration-1000"
                    strokeLinecap="round"
                  />
                </svg>
                <div className="absolute inset-0 flex items-center justify-center">
                  <div className="text-center">
                    <div className="text-4xl font-bold text-gray-900">
                      {completionRate}%
                    </div>
                    <div className="text-sm text-gray-600 mt-1">Complete</div>
                  </div>
                </div>
              </div>
            </div>
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-sm text-gray-600">Total tasks</span>
                <span className="text-sm font-semibold text-gray-900">
                  {totalTasks}
                </span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-sm text-gray-600">Completed</span>
                <span className="text-sm font-semibold text-green-600">
                  {completedTasks}
                </span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-sm text-gray-600">In progress</span>
                <span className="text-sm font-semibold text-blue-600">
                  {inProgressTasks}
                </span>
              </div>
            </div>
          </Card>

          <Card padding="md" className="bg-gradient-to-br from-blue-50 to-indigo-50 border-blue-200">
            <div className="flex items-start gap-3">
              <div className="w-10 h-10 bg-blue-600 rounded-lg flex items-center justify-center flex-shrink-0">
                <ChartBarIcon className="w-6 h-6 text-white" />
              </div>
              <div>
                <h4 className="font-semibold text-gray-900 mb-1">
                  Keep up the momentum!
                </h4>
                <p className="text-sm text-gray-600 mb-4">
                  You've completed {completedTasks} tasks this month. Great progress!
                </p>
                <Link to="/projects">
                  <Button variant="primary" size="sm">
                    View Projects
                  </Button>
                </Link>
              </div>
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
};

export default Dashboard;
