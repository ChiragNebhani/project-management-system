"""
Comprehensive tests for the project management system.
Tests models, GraphQL queries, mutations, and multi-tenancy isolation.
"""

from django.test import TestCase, TransactionTestCase
from django.core.exceptions import ValidationError
from django.utils import timezone
from datetime import timedelta
import json

from graphene.test import Client
from core.models import Organization, Project, Task, TaskComment
from core.schema import schema


class OrganizationModelTests(TestCase):
    """Test Organization model."""

    def test_create_organization(self):
        org = Organization.objects.create(
            name='Test Corp',
            slug='test-corp',
            contact_email='test@example.com'
        )
        self.assertEqual(org.name, 'Test Corp')
        self.assertTrue(org.is_active)

    def test_auto_slug_generation(self):
        org = Organization.objects.create(
            name='Auto Slug Test',
            contact_email='test@example.com'
        )
        self.assertEqual(org.slug, 'auto-slug-test')

    def test_unique_slug_constraint(self):
        Organization.objects.create(
            name='Test 1',
            slug='test-slug',
            contact_email='test1@example.com'
        )
        with self.assertRaises(Exception):
            Organization.objects.create(
                name='Test 2',
                slug='test-slug',
                contact_email='test2@example.com'
            )


class ProjectModelTests(TestCase):
    """Test Project model."""

    def setUp(self):
        self.org = Organization.objects.create(
            name='Test Org',
            slug='test-org',
            contact_email='test@example.com'
        )

    def test_create_project(self):
        project = Project.objects.create(
            organization=self.org,
            name='Test Project',
            description='Test Description',
            status=Project.STATUS_ACTIVE
        )
        self.assertEqual(project.name, 'Test Project')
        self.assertEqual(project.organization, self.org)

    def test_project_requires_organization(self):
        with self.assertRaises(Exception):
            Project.objects.create(
                name='Invalid Project',
                status=Project.STATUS_ACTIVE
            )

    def test_unique_project_name_per_organization(self):
        Project.objects.create(
            organization=self.org,
            name='Unique Project',
            status=Project.STATUS_ACTIVE
        )
        with self.assertRaises(Exception):
            Project.objects.create(
                organization=self.org,
                name='Unique Project',
                status=Project.STATUS_ACTIVE
            )


class TaskModelTests(TestCase):
    """Test Task model."""

    def setUp(self):
        self.org = Organization.objects.create(
            name='Test Org',
            slug='test-org',
            contact_email='test@example.com'
        )
        self.project = Project.objects.create(
            organization=self.org,
            name='Test Project',
            status=Project.STATUS_ACTIVE
        )

    def test_create_task(self):
        task = Task.objects.create(
            project=self.project,
            title='Test Task',
            description='Test Description',
            status=Task.STATUS_TODO,
            priority=Task.PRIORITY_MEDIUM,
            assignee_email='assignee@example.com'
        )
        self.assertEqual(task.title, 'Test Task')
        self.assertEqual(task.project, self.project)

    def test_task_organization_property(self):
        task = Task.objects.create(
            project=self.project,
            title='Test Task',
            status=Task.STATUS_TODO
        )
        self.assertEqual(task.organization, self.org)


class TaskCommentModelTests(TestCase):
    """Test TaskComment model."""

    def setUp(self):
        self.org = Organization.objects.create(
            name='Test Org',
            slug='test-org',
            contact_email='test@example.com'
        )
        self.project = Project.objects.create(
            organization=self.org,
            name='Test Project',
            status=Project.STATUS_ACTIVE
        )
        self.task = Task.objects.create(
            project=self.project,
            title='Test Task',
            status=Task.STATUS_TODO
        )

    def test_create_comment(self):
        comment = TaskComment.objects.create(
            task=self.task,
            content='Test comment',
            author_email='author@example.com'
        )
        self.assertEqual(comment.content, 'Test comment')
        self.assertEqual(comment.task, self.task)

    def test_comment_organization_property(self):
        comment = TaskComment.objects.create(
            task=self.task,
            content='Test comment',
            author_email='author@example.com'
        )
        self.assertEqual(comment.organization, self.org)


class GraphQLQueryTests(TransactionTestCase):
    """Test GraphQL queries with multi-tenancy."""

    def setUp(self):
        self.client = Client(schema)
        
        # Create two organizations
        self.org1 = Organization.objects.create(
            name='Org 1',
            slug='org1',
            contact_email='org1@example.com'
        )
        self.org2 = Organization.objects.create(
            name='Org 2',
            slug='org2',
            contact_email='org2@example.com'
        )
        
        # Create projects for each org
        self.project1 = Project.objects.create(
            organization=self.org1,
            name='Project 1',
            status=Project.STATUS_ACTIVE
        )
        self.project2 = Project.objects.create(
            organization=self.org2,
            name='Project 2',
            status=Project.STATUS_ACTIVE
        )

    def test_query_organizations(self):
        query = '''
            query {
                organizations {
                    id
                    name
                    slug
                }
            }
        '''
        result = self.client.execute(query)
        self.assertIsNone(result.get('errors'))
        self.assertEqual(len(result['data']['organizations']), 2)

    def test_query_projects_with_organization_isolation(self):
        query = '''
            query($orgSlug: String!) {
                projects(organizationSlug: $orgSlug) {
                    id
                    name
                }
            }
        '''
        result = self.client.execute(query, variables={'orgSlug': 'org1'})
        self.assertIsNone(result.get('errors'))
        self.assertEqual(len(result['data']['projects']), 1)
        self.assertEqual(result['data']['projects'][0]['name'], 'Project 1')

    def test_query_project_statistics(self):
        # Add some tasks
        Task.objects.create(
            project=self.project1,
            title='Task 1',
            status=Task.STATUS_DONE
        )
        Task.objects.create(
            project=self.project1,
            title='Task 2',
            status=Task.STATUS_TODO
        )
        
        query = '''
            query($orgSlug: String!) {
                projectStatistics(organizationSlug: $orgSlug) {
                    totalProjects
                    totalTasks
                    completedTasks
                    overallCompletionRate
                }
            }
        '''
        result = self.client.execute(query, variables={'orgSlug': 'org1'})
        self.assertIsNone(result.get('errors'))
        stats = result['data']['projectStatistics']
        self.assertEqual(stats['totalProjects'], 1)
        self.assertEqual(stats['totalTasks'], 2)
        self.assertEqual(stats['completedTasks'], 1)
        self.assertEqual(stats['overallCompletionRate'], 50.0)


class GraphQLMutationTests(TransactionTestCase):
    """Test GraphQL mutations."""

    def setUp(self):
        self.client = Client(schema)
        self.org = Organization.objects.create(
            name='Test Org',
            slug='test-org',
            contact_email='test@example.com'
        )

    def test_create_project(self):
        mutation = '''
            mutation($orgSlug: String!, $name: String!, $description: String!) {
                createProject(organizationSlug: $orgSlug, name: $name, description: $description) {
                    project {
                        id
                        name
                        description
                    }
                    errors
                }
            }
        '''
        variables = {
            'orgSlug': 'test-org',
            'name': 'New Project',
            'description': 'New Description'
        }
        result = self.client.execute(mutation, variables=variables)
        self.assertIsNone(result.get('errors'))
        self.assertIsNone(result['data']['createProject']['errors'])
        self.assertEqual(result['data']['createProject']['project']['name'], 'New Project')

    def test_create_task(self):
        project = Project.objects.create(
            organization=self.org,
            name='Test Project',
            status=Project.STATUS_ACTIVE
        )
        
        mutation = '''
            mutation($projectId: ID!, $orgSlug: String!, $title: String!) {
                createTask(projectId: $projectId, organizationSlug: $orgSlug, title: $title) {
                    task {
                        id
                        title
                    }
                    errors
                }
            }
        '''
        variables = {
            'projectId': str(project.id),
            'orgSlug': 'test-org',
            'title': 'New Task'
        }
        result = self.client.execute(mutation, variables=variables)
        self.assertIsNone(result.get('errors'))
        self.assertIsNone(result['data']['createTask']['errors'])
        self.assertEqual(result['data']['createTask']['task']['title'], 'New Task')

    def test_update_task_status(self):
        project = Project.objects.create(
            organization=self.org,
            name='Test Project',
            status=Project.STATUS_ACTIVE
        )
        task = Task.objects.create(
            project=project,
            title='Test Task',
            status=Task.STATUS_TODO
        )
        
        mutation = '''
            mutation($id: ID!, $orgSlug: String!, $status: String!) {
                updateTask(id: $id, organizationSlug: $orgSlug, status: $status) {
                    task {
                        id
                        status
                    }
                    errors
                }
            }
        '''
        variables = {
            'id': str(task.id),
            'orgSlug': 'test-org',
            'status': Task.STATUS_DONE
        }
        result = self.client.execute(mutation, variables=variables)
        self.assertIsNone(result.get('errors'))
        self.assertIsNone(result['data']['updateTask']['errors'])
        self.assertEqual(result['data']['updateTask']['task']['status'], Task.STATUS_DONE)

    def test_create_comment(self):
        project = Project.objects.create(
            organization=self.org,
            name='Test Project',
            status=Project.STATUS_ACTIVE
        )
        task = Task.objects.create(
            project=project,
            title='Test Task',
            status=Task.STATUS_TODO
        )
        
        mutation = '''
            mutation($taskId: ID!, $orgSlug: String!, $content: String!, $authorEmail: String!) {
                createTaskComment(
                    taskId: $taskId,
                    organizationSlug: $orgSlug,
                    content: $content,
                    authorEmail: $authorEmail
                ) {
                    comment {
                        id
                        content
                    }
                    errors
                }
            }
        '''
        variables = {
            'taskId': str(task.id),
            'orgSlug': 'test-org',
            'content': 'Test comment',
            'authorEmail': 'test@example.com'
        }
        result = self.client.execute(mutation, variables=variables)
        self.assertIsNone(result.get('errors'))
        self.assertIsNone(result['data']['createTaskComment']['errors'])
        self.assertEqual(result['data']['createTaskComment']['comment']['content'], 'Test comment')


class MultiTenancyIsolationTests(TransactionTestCase):
    """Test multi-tenancy data isolation."""

    def setUp(self):
        self.client = Client(schema)
        
        self.org1 = Organization.objects.create(
            name='Org 1',
            slug='org1',
            contact_email='org1@example.com'
        )
        self.org2 = Organization.objects.create(
            name='Org 2',
            slug='org2',
            contact_email='org2@example.com'
        )
        
        self.project1 = Project.objects.create(
            organization=self.org1,
            name='Project 1',
            status=Project.STATUS_ACTIVE
        )
        self.project2 = Project.objects.create(
            organization=self.org2,
            name='Project 2',
            status=Project.STATUS_ACTIVE
        )

    def test_cannot_access_other_org_project(self):
        query = '''
            query($id: ID!, $orgSlug: String!) {
                project(id: $id, organizationSlug: $orgSlug) {
                    id
                    name
                }
            }
        '''
        # Try to access org1's project with org2's slug
        result = self.client.execute(
            query,
            variables={'id': str(self.project1.id), 'orgSlug': 'org2'}
        )
        self.assertIsNone(result.get('errors'))
        self.assertIsNone(result['data']['project'])

    def test_cannot_create_task_in_other_org_project(self):
        mutation = '''
            mutation($projectId: ID!, $orgSlug: String!, $title: String!) {
                createTask(projectId: $projectId, organizationSlug: $orgSlug, title: $title) {
                    task {
                        id
                    }
                    errors
                }
            }
        '''
        # Try to create task in org1's project with org2's slug
        result = self.client.execute(
            mutation,
            variables={
                'projectId': str(self.project1.id),
                'orgSlug': 'org2',
                'title': 'Unauthorized Task'
            }
        )
        self.assertIsNotNone(result['data']['createTask']['errors'])
        self.assertIsNone(result['data']['createTask']['task'])
