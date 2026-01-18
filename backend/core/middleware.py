"""
Middleware for organization-based multi-tenancy.
Provides organization context extraction and enforcement.
"""

import logging
from django.http import JsonResponse

logger = logging.getLogger(__name__)


class OrganizationMiddleware:
    """
    Middleware to handle organization context.
    Extracts organization slug from headers and validates access.
    """
    
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Extract organization slug from header
        org_slug = request.headers.get('X-Organization-Slug')
        
        # Store in request for use in views/resolvers
        request.organization_slug = org_slug
        request.organization = None
        
        # For GraphQL requests, organization will be validated in resolvers
        # This allows for flexible organization handling
        if org_slug:
            from core.models import Organization
            try:
                org = Organization.objects.filter(
                    slug=org_slug,
                    is_active=True
                ).first()
                request.organization = org
                if not org:
                    logger.warning(f"Organization not found or inactive: {org_slug}")
            except Exception as e:
                logger.error(f"Error fetching organization: {e}")

        response = self.get_response(request)
        return response
