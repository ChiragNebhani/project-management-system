"""
Core models for the project management system.
Implements multi-tenant architecture with organization-based data isolation.
"""

from django.db import models
from django.core.validators import EmailValidator, RegexValidator
from django.utils.text import slugify
from django.core.exceptions import ValidationError


class BaseModel(models.Model):
    """Abstract base model with common fields."""
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class Organization(BaseModel):
    """
    Organization model for multi-tenancy.
    All data is scoped to an organization.
    """
    name = models.CharField(
        max_length=100,
        unique=True,
        help_text="Organization name"
    )
    slug = models.SlugField(
        max_length=100,
        unique=True,
        db_index=True,
        validators=[
            RegexValidator(
                regex=r'^[a-z0-9-]+$',
                message='Slug must contain only lowercase letters, numbers, and hyphens'
            )
        ],
        help_text="URL-friendly organization identifier"
    )
    contact_email = models.EmailField(
        validators=[EmailValidator()],
        help_text="Primary contact email for the organization"
    )
    is_active = models.BooleanField(
        default=True,
        help_text="Whether the organization is active"
    )

    class Meta:
        db_table = 'organizations'
        ordering = ['name']
        indexes = [
            models.Index(fields=['slug', 'is_active']),
        ]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def clean(self):
        super().clean()
        if self.slug:
            self.slug = self.slug.lower()


class OrganizationScopedModel(BaseModel):
    """Abstract model for organization-scoped data."""
    organization = models.ForeignKey(
        Organization,
        on_delete=models.CASCADE,
        related_name='%(class)ss',
        db_index=True
    )

    class Meta:
        abstract = True

    def clean(self):
        super().clean()
        if not self.organization_id:
            raise ValidationError("Organization is required")


class Project(OrganizationScopedModel):
    """Project model with organization-based isolation."""
    
    STATUS_ACTIVE = 'ACTIVE'
    STATUS_COMPLETED = 'COMPLETED'
    STATUS_ON_HOLD = 'ON_HOLD'
    STATUS_ARCHIVED = 'ARCHIVED'
    
    STATUS_CHOICES = [
        (STATUS_ACTIVE, 'Active'),
        (STATUS_COMPLETED, 'Completed'),
        (STATUS_ON_HOLD, 'On Hold'),
        (STATUS_ARCHIVED, 'Archived'),
    ]

    name = models.CharField(
        max_length=200,
        help_text="Project name"
    )
    description = models.TextField(
        blank=True,
        help_text="Detailed project description"
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_ACTIVE,
        db_index=True,
        help_text="Current project status"
    )
    due_date = models.DateField(
        null=True,
        blank=True,
        db_index=True,
        help_text="Project deadline"
    )

    class Meta:
        db_table = 'projects'
        ordering = ['-created_at']
        unique_together = [['organization', 'name']]
        indexes = [
            models.Index(fields=['organization', 'status']),
            models.Index(fields=['organization', 'due_date']),
        ]

    def __str__(self):
        return f"{self.organization.name} - {self.name}"

    def clean(self):
        super().clean()
        if self.due_date and self.created_at and self.due_date < self.created_at.date():
            raise ValidationError("Due date cannot be in the past")


class Task(BaseModel):
    """Task model linked to projects."""
    
    STATUS_TODO = 'TODO'
    STATUS_IN_PROGRESS = 'IN_PROGRESS'
    STATUS_DONE = 'DONE'
    STATUS_BLOCKED = 'BLOCKED'
    
    STATUS_CHOICES = [
        (STATUS_TODO, 'To Do'),
        (STATUS_IN_PROGRESS, 'In Progress'),
        (STATUS_DONE, 'Done'),
        (STATUS_BLOCKED, 'Blocked'),
    ]

    PRIORITY_LOW = 'LOW'
    PRIORITY_MEDIUM = 'MEDIUM'
    PRIORITY_HIGH = 'HIGH'
    PRIORITY_CRITICAL = 'CRITICAL'

    PRIORITY_CHOICES = [
        (PRIORITY_LOW, 'Low'),
        (PRIORITY_MEDIUM, 'Medium'),
        (PRIORITY_HIGH, 'High'),
        (PRIORITY_CRITICAL, 'Critical'),
    ]

    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name='tasks',
        db_index=True
    )
    title = models.CharField(
        max_length=200,
        help_text="Task title"
    )
    description = models.TextField(
        blank=True,
        help_text="Detailed task description"
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_TODO,
        db_index=True,
        help_text="Current task status"
    )
    priority = models.CharField(
        max_length=20,
        choices=PRIORITY_CHOICES,
        default=PRIORITY_MEDIUM,
        db_index=True,
        help_text="Task priority"
    )
    assignee_email = models.EmailField(
        blank=True,
        validators=[EmailValidator()],
        db_index=True,
        help_text="Email of the person assigned to this task"
    )
    due_date = models.DateTimeField(
        null=True,
        blank=True,
        db_index=True,
        help_text="Task deadline"
    )

    class Meta:
        db_table = 'tasks'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['project', 'status']),
            models.Index(fields=['project', 'assignee_email']),
            models.Index(fields=['status', 'priority']),
        ]

    def __str__(self):
        return f"{self.project.name} - {self.title}"

    @property
    def organization(self):
        """Get the organization through the project relationship."""
        return self.project.organization

    def clean(self):
        super().clean()
        if self.due_date and self.created_at and self.due_date < self.created_at:
            raise ValidationError("Due date cannot be in the past")


class TaskComment(BaseModel):
    """Comments on tasks for collaboration."""
    
    task = models.ForeignKey(
        Task,
        on_delete=models.CASCADE,
        related_name='comments',
        db_index=True
    )
    content = models.TextField(
        help_text="Comment content"
    )
    author_email = models.EmailField(
        validators=[EmailValidator()],
        db_index=True,
        help_text="Email of the comment author"
    )

    class Meta:
        db_table = 'task_comments'
        ordering = ['created_at']
        indexes = [
            models.Index(fields=['task', 'created_at']),
            models.Index(fields=['author_email', 'created_at']),
        ]

    def __str__(self):
        return f"Comment on {self.task.title} by {self.author_email}"

    @property
    def organization(self):
        """Get the organization through the task -> project relationship."""
        return self.task.project.organization

    def clean(self):
        super().clean()
        if not self.content or not self.content.strip():
            raise ValidationError("Comment content cannot be empty")
        if len(self.content) > 5000:
            raise ValidationError("Comment content is too long (max 5000 characters)")
