"""
GraphQL schema for the project management system.
Implements organization-scoped queries and mutations with proper data isolation.
"""

import graphene
from graphene_django import DjangoObjectType
from django.db.models import Q, Count, Case, When, IntegerField
from django.core.exceptions import ValidationError
from datetime import datetime
import logging

from .models import Organization, Project, Task, TaskComment

logger = logging.getLogger(__name__)


# Object Types
class OrganizationType(DjangoObjectType):
    class Meta:
        model = Organization
        fields = ('id', 'name', 'slug', 'contact_email', 'is_active', 'created_at', 'updated_at')


class ProjectType(DjangoObjectType):
    task_count = graphene.Int()
    completed_tasks = graphene.Int()
    completion_rate = graphene.Float()
    
    class Meta:
        model = Project
        fields = ('id', 'organization', 'name', 'description', 'status', 'due_date', 
                  'created_at', 'updated_at', 'tasks')

    def resolve_task_count(self, info):
        return self.tasks.count()

    def resolve_completed_tasks(self, info):
        return self.tasks.filter(status=Task.STATUS_DONE).count()

    def resolve_completion_rate(self, info):
        total = self.tasks.count()
        if total == 0:
            return 0.0
        completed = self.tasks.filter(status=Task.STATUS_DONE).count()
        return round((completed / total) * 100, 2)


class TaskType(DjangoObjectType):
    comment_count = graphene.Int()
    
    class Meta:
        model = Task
        fields = ('id', 'project', 'title', 'description', 'status', 'priority',
                  'assignee_email', 'due_date', 'created_at', 'updated_at', 'comments')

    def resolve_comment_count(self, info):
        return self.comments.count()


class TaskCommentType(DjangoObjectType):
    class Meta:
        model = TaskComment
        fields = ('id', 'task', 'content', 'author_email', 'created_at', 'updated_at')


# Statistics Type
class ProjectStatistics(graphene.ObjectType):
    total_projects = graphene.Int()
    active_projects = graphene.Int()
    completed_projects = graphene.Int()
    total_tasks = graphene.Int()
    completed_tasks = graphene.Int()
    overall_completion_rate = graphene.Float()


# Query Class
class Query(graphene.ObjectType):
    # Organization queries
    organizations = graphene.List(OrganizationType)
    organization = graphene.Field(OrganizationType, slug=graphene.String(required=True))
    
    # Project queries
    projects = graphene.List(
        ProjectType,
        organization_slug=graphene.String(required=True),
        status=graphene.String(),
        search=graphene.String()
    )
    project = graphene.Field(
        ProjectType,
        id=graphene.ID(required=True),
        organization_slug=graphene.String(required=True)
    )
    
    # Task queries
    tasks = graphene.List(
        TaskType,
        project_id=graphene.ID(),
        organization_slug=graphene.String(required=True),
        status=graphene.String(),
        assignee_email=graphene.String()
    )
    task = graphene.Field(
        TaskType,
        id=graphene.ID(required=True),
        organization_slug=graphene.String(required=True)
    )
    
    # Comment queries
    task_comments = graphene.List(
        TaskCommentType,
        task_id=graphene.ID(required=True),
        organization_slug=graphene.String(required=True)
    )
    
    # Statistics
    project_statistics = graphene.Field(
        ProjectStatistics,
        organization_slug=graphene.String(required=True)
    )

    # Resolvers
    def resolve_organizations(self, info):
        return Organization.objects.filter(is_active=True)

    def resolve_organization(self, info, slug):
        try:
            return Organization.objects.get(slug=slug, is_active=True)
        except Organization.DoesNotExist:
            return None

    def resolve_projects(self, info, organization_slug, status=None, search=None):
        try:
            org = Organization.objects.get(slug=organization_slug, is_active=True)
        except Organization.DoesNotExist:
            logger.warning(f"Organization not found: {organization_slug}")
            return []

        queryset = Project.objects.filter(organization=org).select_related('organization')
        
        if status:
            queryset = queryset.filter(status=status)
        
        if search:
            queryset = queryset.filter(
                Q(name__icontains=search) | Q(description__icontains=search)
            )
        
        return queryset.prefetch_related('tasks')

    def resolve_project(self, info, id, organization_slug):
        try:
            org = Organization.objects.get(slug=organization_slug, is_active=True)
            return Project.objects.select_related('organization').prefetch_related(
                'tasks'
            ).get(id=id, organization=org)
        except (Organization.DoesNotExist, Project.DoesNotExist):
            return None

    def resolve_tasks(self, info, organization_slug, project_id=None, status=None, assignee_email=None):
        try:
            org = Organization.objects.get(slug=organization_slug, is_active=True)
        except Organization.DoesNotExist:
            logger.warning(f"Organization not found: {organization_slug}")
            return []

        queryset = Task.objects.filter(
            project__organization=org
        ).select_related('project', 'project__organization')
        
        if project_id:
            queryset = queryset.filter(project_id=project_id)
        
        if status:
            queryset = queryset.filter(status=status)
        
        if assignee_email:
            queryset = queryset.filter(assignee_email=assignee_email)
        
        return queryset.prefetch_related('comments')

    def resolve_task(self, info, id, organization_slug):
        try:
            org = Organization.objects.get(slug=organization_slug, is_active=True)
            return Task.objects.select_related(
                'project', 'project__organization'
            ).prefetch_related('comments').get(
                id=id, project__organization=org
            )
        except (Organization.DoesNotExist, Task.DoesNotExist):
            return None

    def resolve_task_comments(self, info, task_id, organization_slug):
        try:
            org = Organization.objects.get(slug=organization_slug, is_active=True)
            task = Task.objects.get(id=task_id, project__organization=org)
            return TaskComment.objects.filter(task=task).select_related('task')
        except (Organization.DoesNotExist, Task.DoesNotExist):
            return []

    def resolve_project_statistics(self, info, organization_slug):
        try:
            org = Organization.objects.get(slug=organization_slug, is_active=True)
        except Organization.DoesNotExist:
            return ProjectStatistics(
                total_projects=0,
                active_projects=0,
                completed_projects=0,
                total_tasks=0,
                completed_tasks=0,
                overall_completion_rate=0.0
            )

        projects = Project.objects.filter(organization=org)
        total_projects = projects.count()
        active_projects = projects.filter(status=Project.STATUS_ACTIVE).count()
        completed_projects = projects.filter(status=Project.STATUS_COMPLETED).count()

        tasks = Task.objects.filter(project__organization=org)
        total_tasks = tasks.count()
        completed_tasks = tasks.filter(status=Task.STATUS_DONE).count()
        
        completion_rate = 0.0
        if total_tasks > 0:
            completion_rate = round((completed_tasks / total_tasks) * 100, 2)

        return ProjectStatistics(
            total_projects=total_projects,
            active_projects=active_projects,
            completed_projects=completed_projects,
            total_tasks=total_tasks,
            completed_tasks=completed_tasks,
            overall_completion_rate=completion_rate
        )


# Mutations
class CreateOrganization(graphene.Mutation):
    class Arguments:
        name = graphene.String(required=True)
        slug = graphene.String()
        contact_email = graphene.String(required=True)

    organization = graphene.Field(OrganizationType)
    errors = graphene.List(graphene.String)

    def mutate(self, info, name, contact_email, slug=None):
        try:
            organization = Organization(
                name=name,
                contact_email=contact_email
            )
            if slug:
                organization.slug = slug
            organization.full_clean()
            organization.save()
            return CreateOrganization(organization=organization, errors=None)
        except ValidationError as e:
            return CreateOrganization(organization=None, errors=e.messages)
        except Exception as e:
            logger.error(f"Error creating organization: {e}")
            return CreateOrganization(organization=None, errors=[str(e)])


class CreateProject(graphene.Mutation):
    class Arguments:
        organization_slug = graphene.String(required=True)
        name = graphene.String(required=True)
        description = graphene.String()
        status = graphene.String()
        due_date = graphene.Date()

    project = graphene.Field(ProjectType)
    errors = graphene.List(graphene.String)

    def mutate(self, info, organization_slug, name, description='', status=None, due_date=None):
        try:
            org = Organization.objects.get(slug=organization_slug, is_active=True)
            project = Project(
                organization=org,
                name=name,
                description=description,
                status=status or Project.STATUS_ACTIVE,
                due_date=due_date
            )
            project.full_clean()
            project.save()
            return CreateProject(project=project, errors=None)
        except Organization.DoesNotExist:
            return CreateProject(project=None, errors=["Organization not found"])
        except ValidationError as e:
            return CreateProject(project=None, errors=e.messages)
        except Exception as e:
            logger.error(f"Error creating project: {e}")
            return CreateProject(project=None, errors=[str(e)])


class UpdateProject(graphene.Mutation):
    class Arguments:
        id = graphene.ID(required=True)
        organization_slug = graphene.String(required=True)
        name = graphene.String()
        description = graphene.String()
        status = graphene.String()
        due_date = graphene.Date()

    project = graphene.Field(ProjectType)
    errors = graphene.List(graphene.String)

    def mutate(self, info, id, organization_slug, name=None, description=None, status=None, due_date=None):
        try:
            org = Organization.objects.get(slug=organization_slug, is_active=True)
            project = Project.objects.get(id=id, organization=org)
            
            if name is not None:
                project.name = name
            if description is not None:
                project.description = description
            if status is not None:
                project.status = status
            if due_date is not None:
                project.due_date = due_date
            
            project.full_clean()
            project.save()
            return UpdateProject(project=project, errors=None)
        except (Organization.DoesNotExist, Project.DoesNotExist):
            return UpdateProject(project=None, errors=["Project not found"])
        except ValidationError as e:
            return UpdateProject(project=None, errors=e.messages)
        except Exception as e:
            logger.error(f"Error updating project: {e}")
            return UpdateProject(project=None, errors=[str(e)])


class DeleteProject(graphene.Mutation):
    class Arguments:
        id = graphene.ID(required=True)
        organization_slug = graphene.String(required=True)

    success = graphene.Boolean()
    errors = graphene.List(graphene.String)

    def mutate(self, info, id, organization_slug):
        try:
            org = Organization.objects.get(slug=organization_slug, is_active=True)
            project = Project.objects.get(id=id, organization=org)
            project.delete()
            return DeleteProject(success=True, errors=None)
        except (Organization.DoesNotExist, Project.DoesNotExist):
            return DeleteProject(success=False, errors=["Project not found"])
        except Exception as e:
            logger.error(f"Error deleting project: {e}")
            return DeleteProject(success=False, errors=[str(e)])


class CreateTask(graphene.Mutation):
    class Arguments:
        project_id = graphene.ID(required=True)
        organization_slug = graphene.String(required=True)
        title = graphene.String(required=True)
        description = graphene.String()
        status = graphene.String()
        priority = graphene.String()
        assignee_email = graphene.String()
        due_date = graphene.DateTime()

    task = graphene.Field(TaskType)
    errors = graphene.List(graphene.String)

    def mutate(self, info, project_id, organization_slug, title, description='', 
               status=None, priority=None, assignee_email='', due_date=None):
        try:
            org = Organization.objects.get(slug=organization_slug, is_active=True)
            project = Project.objects.get(id=project_id, organization=org)
            
            task = Task(
                project=project,
                title=title,
                description=description,
                status=status or Task.STATUS_TODO,
                priority=priority or Task.PRIORITY_MEDIUM,
                assignee_email=assignee_email,
                due_date=due_date
            )
            task.full_clean()
            task.save()
            return CreateTask(task=task, errors=None)
        except (Organization.DoesNotExist, Project.DoesNotExist):
            return CreateTask(task=None, errors=["Project not found"])
        except ValidationError as e:
            return CreateTask(task=None, errors=e.messages)
        except Exception as e:
            logger.error(f"Error creating task: {e}")
            return CreateTask(task=None, errors=[str(e)])


class UpdateTask(graphene.Mutation):
    class Arguments:
        id = graphene.ID(required=True)
        organization_slug = graphene.String(required=True)
        title = graphene.String()
        description = graphene.String()
        status = graphene.String()
        priority = graphene.String()
        assignee_email = graphene.String()
        due_date = graphene.DateTime()

    task = graphene.Field(TaskType)
    errors = graphene.List(graphene.String)

    def mutate(self, info, id, organization_slug, title=None, description=None, 
               status=None, priority=None, assignee_email=None, due_date=None):
        try:
            org = Organization.objects.get(slug=organization_slug, is_active=True)
            task = Task.objects.get(id=id, project__organization=org)
            
            if title is not None:
                task.title = title
            if description is not None:
                task.description = description
            if status is not None:
                task.status = status
            if priority is not None:
                task.priority = priority
            if assignee_email is not None:
                task.assignee_email = assignee_email
            if due_date is not None:
                task.due_date = due_date
            
            task.full_clean()
            task.save()
            return UpdateTask(task=task, errors=None)
        except (Organization.DoesNotExist, Task.DoesNotExist):
            return UpdateTask(task=None, errors=["Task not found"])
        except ValidationError as e:
            return UpdateTask(task=None, errors=e.messages)
        except Exception as e:
            logger.error(f"Error updating task: {e}")
            return UpdateTask(task=None, errors=[str(e)])


class DeleteTask(graphene.Mutation):
    class Arguments:
        id = graphene.ID(required=True)
        organization_slug = graphene.String(required=True)

    success = graphene.Boolean()
    errors = graphene.List(graphene.String)

    def mutate(self, info, id, organization_slug):
        try:
            org = Organization.objects.get(slug=organization_slug, is_active=True)
            task = Task.objects.get(id=id, project__organization=org)
            task.delete()
            return DeleteTask(success=True, errors=None)
        except (Organization.DoesNotExist, Task.DoesNotExist):
            return DeleteTask(success=False, errors=["Task not found"])
        except Exception as e:
            logger.error(f"Error deleting task: {e}")
            return DeleteTask(success=False, errors=[str(e)])


class CreateTaskComment(graphene.Mutation):
    class Arguments:
        task_id = graphene.ID(required=True)
        organization_slug = graphene.String(required=True)
        content = graphene.String(required=True)
        author_email = graphene.String(required=True)

    comment = graphene.Field(TaskCommentType)
    errors = graphene.List(graphene.String)

    def mutate(self, info, task_id, organization_slug, content, author_email):
        try:
            org = Organization.objects.get(slug=organization_slug, is_active=True)
            task = Task.objects.get(id=task_id, project__organization=org)
            
            comment = TaskComment(
                task=task,
                content=content,
                author_email=author_email
            )
            comment.full_clean()
            comment.save()
            return CreateTaskComment(comment=comment, errors=None)
        except (Organization.DoesNotExist, Task.DoesNotExist):
            return CreateTaskComment(comment=None, errors=["Task not found"])
        except ValidationError as e:
            return CreateTaskComment(comment=None, errors=e.messages)
        except Exception as e:
            logger.error(f"Error creating comment: {e}")
            return CreateTaskComment(comment=None, errors=[str(e)])


class UpdateTaskComment(graphene.Mutation):
    class Arguments:
        id = graphene.ID(required=True)
        organization_slug = graphene.String(required=True)
        content = graphene.String(required=True)

    comment = graphene.Field(TaskCommentType)
    errors = graphene.List(graphene.String)

    def mutate(self, info, id, organization_slug, content):
        try:
            org = Organization.objects.get(slug=organization_slug, is_active=True)
            comment = TaskComment.objects.get(id=id, task__project__organization=org)
            comment.content = content
            comment.full_clean()
            comment.save()
            return UpdateTaskComment(comment=comment, errors=None)
        except (Organization.DoesNotExist, TaskComment.DoesNotExist):
            return UpdateTaskComment(comment=None, errors=["Comment not found"])
        except ValidationError as e:
            return UpdateTaskComment(comment=None, errors=e.messages)
        except Exception as e:
            logger.error(f"Error updating comment: {e}")
            return UpdateTaskComment(comment=None, errors=[str(e)])


class DeleteTaskComment(graphene.Mutation):
    class Arguments:
        id = graphene.ID(required=True)
        organization_slug = graphene.String(required=True)

    success = graphene.Boolean()
    errors = graphene.List(graphene.String)

    def mutate(self, info, id, organization_slug):
        try:
            org = Organization.objects.get(slug=organization_slug, is_active=True)
            comment = TaskComment.objects.get(id=id, task__project__organization=org)
            comment.delete()
            return DeleteTaskComment(success=True, errors=None)
        except (Organization.DoesNotExist, TaskComment.DoesNotExist):
            return DeleteTaskComment(success=False, errors=["Comment not found"])
        except Exception as e:
            logger.error(f"Error deleting comment: {e}")
            return DeleteTaskComment(success=False, errors=[str(e)])


class Mutation(graphene.ObjectType):
    create_organization = CreateOrganization.Field()
    
    create_project = CreateProject.Field()
    update_project = UpdateProject.Field()
    delete_project = DeleteProject.Field()
    
    create_task = CreateTask.Field()
    update_task = UpdateTask.Field()
    delete_task = DeleteTask.Field()
    
    create_task_comment = CreateTaskComment.Field()
    update_task_comment = UpdateTaskComment.Field()
    delete_task_comment = DeleteTaskComment.Field()


# Schema
schema = graphene.Schema(query=Query, mutation=Mutation)
