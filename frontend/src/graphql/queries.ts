/**
 * GraphQL queries for the project management system.
 */

import { gql } from '@apollo/client';

export const GET_ORGANIZATIONS = gql`
  query GetOrganizations {
    organizations {
      id
      name
      slug
      contactEmail
      isActive
    }
  }
`;

export const GET_PROJECTS = gql`
  query GetProjects($organizationSlug: String!, $status: String, $search: String) {
    projects(organizationSlug: $organizationSlug, status: $status, search: $search) {
      id
      name
      description
      status
      dueDate
      createdAt
      taskCount
      completedTasks
      completionRate
    }
  }
`;

export const GET_PROJECT = gql`
  query GetProject($id: ID!, $organizationSlug: String!) {
    project(id: $id, organizationSlug: $organizationSlug) {
      id
      name
      description
      status
      dueDate
      createdAt
      updatedAt
      taskCount
      completedTasks
      completionRate
    }
  }
`;

export const GET_TASKS = gql`
  query GetTasks(
    $organizationSlug: String!
    $projectId: ID
    $status: String
    $assigneeEmail: String
  ) {
    tasks(
      organizationSlug: $organizationSlug
      projectId: $projectId
      status: $status
      assigneeEmail: $assigneeEmail
    ) {
      id
      title
      description
      status
      priority
      assigneeEmail
      dueDate
      createdAt
      commentCount
      project {
        id
        name
      }
    }
  }
`;

export const GET_TASK = gql`
  query GetTask($id: ID!, $organizationSlug: String!) {
    task(id: $id, organizationSlug: $organizationSlug) {
      id
      title
      description
      status
      priority
      assigneeEmail
      dueDate
      createdAt
      updatedAt
      commentCount
      project {
        id
        name
      }
    }
  }
`;

export const GET_TASK_COMMENTS = gql`
  query GetTaskComments($taskId: ID!, $organizationSlug: String!) {
    taskComments(taskId: $taskId, organizationSlug: $organizationSlug) {
      id
      content
      authorEmail
      createdAt
    }
  }
`;

export const GET_PROJECT_STATISTICS = gql`
  query GetProjectStatistics($organizationSlug: String!) {
    projectStatistics(organizationSlug: $organizationSlug) {
      totalProjects
      activeProjects
      completedProjects
      totalTasks
      completedTasks
      overallCompletionRate
    }
  }
`;
