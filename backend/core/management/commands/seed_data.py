"""
Management command to seed the database with sample data.
"""

from django.core.management.base import BaseCommand
from django.utils import timezone
from faker import Faker
from datetime import timedelta
import random

from core.models import Organization, Project, Task, TaskComment

fake = Faker()


class Command(BaseCommand):
    help = 'Seeds the database with sample data'

    def add_arguments(self, parser):
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Clear existing data before seeding',
        )

    def handle(self, *args, **options):
        if options['clear']:
            self.stdout.write('Clearing existing data...')
            TaskComment.objects.all().delete()
            Task.objects.all().delete()
            Project.objects.all().delete()
            Organization.objects.all().delete()
            self.stdout.write(self.style.SUCCESS('✓ Data cleared'))

        self.stdout.write('Creating organizations...')
        orgs = self.create_organizations()
        self.stdout.write(self.style.SUCCESS(f'✓ Created {len(orgs)} organizations'))

        self.stdout.write('Creating projects...')
        projects = self.create_projects(orgs)
        self.stdout.write(self.style.SUCCESS(f'✓ Created {len(projects)} projects'))

        self.stdout.write('Creating tasks...')
        tasks = self.create_tasks(projects)
        self.stdout.write(self.style.SUCCESS(f'✓ Created {len(tasks)} tasks'))

        self.stdout.write('Creating comments...')
        comments = self.create_comments(tasks)
        self.stdout.write(self.style.SUCCESS(f'✓ Created {len(comments)} comments'))

        self.stdout.write(self.style.SUCCESS('\n✓ Database seeded successfully!'))
        self.print_summary(orgs)

    def create_organizations(self):
        orgs = []
        org_data = [
            {'name': 'Acme Corporation', 'slug': 'acme-corp', 'contact_email': 'contact@acme.com'},
            {'name': 'TechStart Inc', 'slug': 'techstart', 'contact_email': 'hello@techstart.com'},
            {'name': 'Global Solutions', 'slug': 'global-solutions', 'contact_email': 'info@globalsolutions.com'},
        ]
        
        for data in org_data:
            org, created = Organization.objects.get_or_create(
                slug=data['slug'],
                defaults=data
            )
            orgs.append(org)
        
        return orgs

    def create_projects(self, orgs):
        projects = []
        statuses = [Project.STATUS_ACTIVE, Project.STATUS_COMPLETED, Project.STATUS_ON_HOLD]
        
        for org in orgs:
            num_projects = random.randint(3, 6)
            for i in range(num_projects):
                due_date = timezone.now().date() + timedelta(days=random.randint(30, 120))
                project = Project.objects.create(
                    organization=org,
                    name=fake.catch_phrase(),
                    description=fake.paragraph(nb_sentences=3),
                    status=random.choice(statuses),
                    due_date=due_date
                )
                projects.append(project)
        
        return projects

    def create_tasks(self, projects):
        tasks = []
        statuses = [Task.STATUS_TODO, Task.STATUS_IN_PROGRESS, Task.STATUS_DONE, Task.STATUS_BLOCKED]
        priorities = [Task.PRIORITY_LOW, Task.PRIORITY_MEDIUM, Task.PRIORITY_HIGH, Task.PRIORITY_CRITICAL]
        
        emails = [
            'john.doe@example.com',
            'jane.smith@example.com',
            'bob.johnson@example.com',
            'alice.williams@example.com',
            'charlie.brown@example.com',
        ]
        
        for project in projects:
            num_tasks = random.randint(5, 12)
            for i in range(num_tasks):
                due_date = timezone.now() + timedelta(days=random.randint(1, 30))
                task = Task.objects.create(
                    project=project,
                    title=fake.sentence(nb_words=6).rstrip('.'),
                    description=fake.paragraph(nb_sentences=2),
                    status=random.choice(statuses),
                    priority=random.choice(priorities),
                    assignee_email=random.choice(emails),
                    due_date=due_date
                )
                tasks.append(task)
        
        return tasks

    def create_comments(self, tasks):
        comments = []
        emails = [
            'john.doe@example.com',
            'jane.smith@example.com',
            'bob.johnson@example.com',
            'alice.williams@example.com',
            'charlie.brown@example.com',
        ]
        
        for task in tasks:
            # Not all tasks have comments
            if random.random() < 0.7:  # 70% chance of having comments
                num_comments = random.randint(1, 5)
                for i in range(num_comments):
                    comment = TaskComment.objects.create(
                        task=task,
                        content=fake.paragraph(nb_sentences=random.randint(1, 3)),
                        author_email=random.choice(emails)
                    )
                    comments.append(comment)
        
        return comments

    def print_summary(self, orgs):
        self.stdout.write('\n' + '='*50)
        self.stdout.write(self.style.SUCCESS('SAMPLE ORGANIZATIONS'))
        self.stdout.write('='*50)
        
        for org in orgs:
            projects = Project.objects.filter(organization=org)
            tasks = Task.objects.filter(project__organization=org)
            
            self.stdout.write(f'\n{org.name} ({org.slug})')
            self.stdout.write(f'  Email: {org.contact_email}')
            self.stdout.write(f'  Projects: {projects.count()}')
            self.stdout.write(f'  Tasks: {tasks.count()}')
            self.stdout.write(f'  Completed Tasks: {tasks.filter(status=Task.STATUS_DONE).count()}')
